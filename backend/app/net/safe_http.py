"""Safe outbound HTTP GET for URLs that came from discovery (Phase 2B S1).

Spec: Phase 2B §11.1 and §12.4. Every hop (the first URL and each redirect):

1. the URL is checked (http/https only, no user info, default ports only, no IP
   literal in any form, no internal hostname);
2. the host is resolved with dnspython, which enforces its own time limit (the
   operating system resolver is never used);
3. every returned address must be public — one bad address refuses the URL;
4. the socket connects to that validated address itself (no second lookup, so
   DNS rebinding between check and connect is impossible); TLS verifies the
   certificate against the original hostname and sends it as SNI; the Host
   header is the hostname; proxy environment variables are never read.

One total deadline covers DNS, connect, TLS, send, headers, body and every
redirect. Per-call socket timeouts cannot cap http.client's header reading, so
a watchdog shuts the active socket down when the deadline passes; the owning
thread then closes it.

A failed, blocked or interrupted fetch never returns body bytes.

The loopback test policy (``AddressPolicy`` with test addresses/ports) can only
be passed in code through ``safe_get(..., _policy=...)``. Nothing in this module
reads environment variables or configuration.
"""
from __future__ import annotations

import http.client
import ipaddress
import re
import socket
import ssl
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol
from urllib.parse import urljoin, urlsplit

import dns.exception
import dns.name
import dns.resolver

DEFAULT_TIMEOUT_S = 30.0
DNS_QUERY_MAX_S = 5.0
MAX_REDIRECTS = 3
DEFAULT_ACCEPT = "text/html,*/*;q=0.5"

_DEFAULT_PORTS = {"http": 80, "https": 443}
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_READ_CHUNK = 65_536

_BLOCKED_NAMES = frozenset({"localhost", "metadata", "metadata.google.internal"})
_BLOCKED_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal",
                     ".intranet", ".lan", ".home", ".home.arpa", ".corp", ".arpa")
_HOST_CHARS = re.compile(r"^[a-z0-9.-]+$")
# a label the system resolver would read as part of an IPv4 literal
_NUMERIC_LABEL = re.compile(r"^(0x[0-9a-f]*|[0-9]+)$")

# Python's ipaddress flags differ between versions: refuse these explicitly too.
_EXTRA_BLOCKED = tuple(ipaddress.ip_network(n) for n in (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
    "172.16.0.0/12", "192.0.0.0/24", "192.168.0.0/16", "198.18.0.0/15",
    "224.0.0.0/4", "240.0.0.0/4",
    "::/128", "::1/128", "fc00::/7", "fe80::/10", "ff00::/8", "2001::/32",
    "2001:db8::/32",
))
_NAT64 = ipaddress.ip_network("64:ff9b::/96")


# --- results and errors ------------------------------------------------------

@dataclass
class SafeResponse:
    """Outcome of ``safe_get``. ``body`` is empty whenever ``ok`` is False."""
    status: Optional[int] = None
    final_url: Optional[str] = None
    content_type: Optional[str] = None
    body: bytes = b""
    truncated: bool = False
    error: Optional[str] = None
    error_kind: Optional[str] = None          # "transient" | "permanent" | None
    blocked: bool = False

    @property
    def ok(self) -> bool:
        return (self.status is not None and 200 <= self.status < 300
                and self.error is None and not self.blocked)


class BlockedDestination(Exception):
    def __init__(self, rule: str):
        super().__init__(rule)
        self.rule = rule


class ResolveError(Exception):
    def __init__(self, rule: str, transient: bool):
        super().__init__(rule)
        self.rule = rule
        self.transient = transient


class _DeadlineExceeded(Exception):
    pass


# --- policy (tests only may widen it) ----------------------------------------

@dataclass(frozen=True)
class AddressPolicy:
    """The production policy is ``DEFAULT_POLICY`` (empty). Tests construct a
    policy with loopback addresses, test ports and a test CA; it can only be
    passed in code (``safe_get(_policy=...)``), never through configuration."""
    test_loopback: frozenset = frozenset()
    test_ports: frozenset = frozenset()
    test_tls_context: Optional[ssl.SSLContext] = field(default=None, compare=False)


DEFAULT_POLICY = AddressPolicy()


# --- step 1: URL ---------------------------------------------------------------

@dataclass(frozen=True)
class _Target:
    scheme: str
    host: str
    port: int
    path: str


def validate_url(url: str, policy: AddressPolicy = DEFAULT_POLICY) -> _Target:
    try:
        parts = urlsplit(url.strip())
    except (ValueError, AttributeError):
        raise BlockedDestination("malformed_url")
    scheme = (parts.scheme or "").lower()
    if scheme not in _DEFAULT_PORTS:
        raise BlockedDestination(f"unsupported scheme: {scheme!r}")
    if "@" in parts.netloc:
        raise BlockedDestination("userinfo_not_allowed")
    try:
        port = parts.port
    except ValueError:
        raise BlockedDestination("invalid_port")
    if port is None:
        port = _DEFAULT_PORTS[scheme]
    elif port != _DEFAULT_PORTS[scheme] and port not in policy.test_ports:
        raise BlockedDestination("non_default_port")

    raw_host = (parts.hostname or "").rstrip(".")
    if not raw_host:
        raise BlockedDestination("missing_host")
    literal = raw_host.split("%", 1)[0]
    try:
        ipaddress.ip_address(literal)
        raise BlockedDestination("ip_literal")
    except ValueError:
        pass
    try:
        host = raw_host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise BlockedDestination("invalid_hostname")
    if not _HOST_CHARS.match(host) or ".." in host:
        raise BlockedDestination("invalid_hostname")
    labels = host.split(".")
    if all(_NUMERIC_LABEL.match(label) for label in labels):
        raise BlockedDestination("ip_literal")
    if labels[-1].isdigit():
        raise BlockedDestination("numeric_tld")
    if len(labels) < 2:
        raise BlockedDestination("single_label_name")
    if host in _BLOCKED_NAMES or host.endswith(_BLOCKED_SUFFIXES):
        raise BlockedDestination("internal_hostname")

    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    return _Target(scheme=scheme, host=host, port=port, path=path)


# --- step 3: addresses -------------------------------------------------------

def _embedded_ipv4(ip: ipaddress.IPv6Address) -> Optional[ipaddress.IPv4Address]:
    if ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    if ip in _NAT64:
        return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    if ip.sixtofour is not None:
        return ip.sixtofour
    return None


def is_allowed_ip(address: str, policy: AddressPolicy = DEFAULT_POLICY) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if str(ip) in policy.test_loopback:
        return True
    if ip.version == 6:
        embedded = _embedded_ipv4(ip)
        if embedded is not None and not is_allowed_ip(str(embedded), DEFAULT_POLICY):
            return False
    if (not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback
            or ip.is_link_local or ip.is_private or ip.is_unspecified):
        return False
    return not any(ip.version == net.version and ip in net for net in _EXTRA_BLOCKED)


# --- step 2: DNS ---------------------------------------------------------------

class Resolver(Protocol):
    def resolve(self, host: str, deadline: float) -> list[str]: ...


class DnsResolver:
    """dnspython-backed resolver: A and AAAA, no search domains, no cache,
    each query limited to min(DNS_QUERY_MAX_S, time left)."""

    def __init__(self, nameservers: Optional[list[str]] = None, port: int = 53,
                 resolver_factory: Callable[..., dns.resolver.Resolver] = dns.resolver.Resolver):
        self._nameservers = nameservers
        self._port = port
        self._factory = resolver_factory

    def _make(self) -> dns.resolver.Resolver:
        try:
            if self._nameservers is not None:
                r = self._factory(configure=False)
                r.nameservers = list(self._nameservers)
                r.port = self._port
            else:
                r = self._factory()
        except dns.resolver.NoResolverConfiguration:
            raise ResolveError("dns_no_configuration", transient=True)
        except Exception:
            raise ResolveError("dns_configuration_error", transient=True)
        r.cache = None
        return r

    def resolve(self, host: str, deadline: float) -> list[str]:
        r = self._make()
        qname = dns.name.from_text(host)          # absolute name, no search list
        addresses: list[str] = []
        for rdtype in ("A", "AAAA"):
            left = deadline - time.monotonic()
            if left <= 0:
                raise ResolveError("deadline_exceeded", transient=True)
            try:
                answer = r.resolve(qname, rdtype, search=False,
                                   lifetime=min(DNS_QUERY_MAX_S, left),
                                   raise_on_no_answer=False)
            except dns.resolver.NXDOMAIN:
                raise ResolveError("dns_nxdomain", transient=False)
            except dns.resolver.NoAnswer:
                continue
            except dns.resolver.NoNameservers:
                raise ResolveError("dns_no_nameservers", transient=True)
            except dns.resolver.NoResolverConfiguration:
                raise ResolveError("dns_no_configuration", transient=True)
            except dns.exception.Timeout:            # includes LifetimeTimeout
                raise ResolveError("dns_timeout", transient=True)
            except dns.exception.DNSException:
                raise ResolveError("dns_error", transient=True)
            if answer.rrset is not None:
                addresses.extend(rr.address for rr in answer.rrset)
        if not addresses:
            raise ResolveError("dns_no_address", transient=False)
        return addresses


# --- step 4: pinned connections + watchdog -----------------------------------

class _Watchdog:
    """At the deadline, shuts the currently active socket down so any blocked
    read or handshake in the request thread returns at once. It never closes
    the socket (the owning thread does), so no file descriptor is closed while
    another thread is using it."""

    def __init__(self, deadline: float):
        self._lock = threading.Lock()
        self._sock: Optional[socket.socket] = None
        self.fired = False
        self._timer = threading.Timer(max(0.0, deadline - time.monotonic()), self._fire)
        self._timer.daemon = True

    def start(self) -> None:
        self._timer.start()

    def watch(self, sock: Optional[socket.socket]) -> None:
        with self._lock:
            self._sock = sock
            fire_now = self.fired
        if fire_now and sock is not None:
            _shutdown(sock)

    def _fire(self) -> None:
        with self._lock:
            self.fired = True
            sock = self._sock
        if sock is not None:
            _shutdown(sock)

    def cancel(self) -> None:
        self._timer.cancel()


def _shutdown(sock: socket.socket) -> None:
    try:
        # the plain-socket method, also for SSLSocket: unblocks the fd without
        # touching the TLS object another thread may be using
        socket.socket.shutdown(sock, socket.SHUT_RDWR)
    except OSError:
        pass


def _open_socket(ip: str, port: int, timeout: float) -> socket.socket:
    """Connect a plain socket to the validated address. No resolver is
    involved (socket.create_connection is deliberately not used)."""
    family = socket.AF_INET6 if ":" in ip else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.settimeout(max(0.001, timeout))
        sock.connect((ip, port))
        peer = sock.getpeername()[0]
        if ipaddress.ip_address(peer.split("%", 1)[0]) != ipaddress.ip_address(ip):
            raise OSError("connected peer differs from the validated address")
        return sock
    except BaseException:
        sock.close()
        raise


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, *, ip: str, deadline: float,
                 watchdog: _Watchdog):
        super().__init__(host, port, timeout=max(0.001, deadline - time.monotonic()))
        self._ip = ip
        self._deadline = deadline
        self._watchdog = watchdog

    def connect(self) -> None:
        self.sock = _open_socket(self._ip, self.port, self._deadline - time.monotonic())
        self._watchdog.watch(self.sock)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, port: int, *, ip: str, deadline: float,
                 watchdog: _Watchdog, context: ssl.SSLContext):
        super().__init__(host, port, timeout=max(0.001, deadline - time.monotonic()),
                         context=context)
        self._ip = ip
        self._deadline = deadline
        self._watchdog = watchdog
        self._tls_context = context

    def connect(self) -> None:
        raw = _open_socket(self._ip, self.port, self._deadline - time.monotonic())
        self._watchdog.watch(raw)
        try:
            tls = self._tls_context.wrap_socket(raw, server_hostname=self.host,
                                                do_handshake_on_connect=False)
        except BaseException:
            raw.close()
            raise
        self.sock = tls                       # owns the fd from here on
        self._watchdog.watch(tls)
        tls.settimeout(max(0.001, self._deadline - time.monotonic()))
        tls.do_handshake()


def _tls_context(policy: AddressPolicy) -> ssl.SSLContext:
    if policy.test_tls_context is not None:
        return policy.test_tls_context
    return ssl.create_default_context()      # check_hostname=True, CERT_REQUIRED


# --- the request ---------------------------------------------------------------

def _time_left(deadline: float) -> float:
    left = deadline - time.monotonic()
    if left <= 0:
        raise _DeadlineExceeded()
    return left


# a socket timeout set to the time left expires at (or a hair before) the
# deadline; treat that as the deadline, not as an ordinary network error
_DEADLINE_SLACK_S = 0.05


def _at_deadline(deadline: float, watchdog: "_Watchdog") -> bool:
    return watchdog.fired or time.monotonic() >= deadline - _DEADLINE_SLACK_S


def _connect(target: _Target, addresses: list[str], deadline: float,
             watchdog: _Watchdog, policy: AddressPolicy) -> http.client.HTTPConnection:
    last_error: Optional[BaseException] = None
    for ip in addresses:
        _time_left(deadline)
        if target.scheme == "https":
            conn: http.client.HTTPConnection = _PinnedHTTPSConnection(
                target.host, target.port, ip=ip, deadline=deadline,
                watchdog=watchdog, context=_tls_context(policy))
        else:
            conn = _PinnedHTTPConnection(target.host, target.port, ip=ip,
                                         deadline=deadline, watchdog=watchdog)
        try:
            conn.connect()
            return conn
        except ssl.SSLCertVerificationError:
            conn.close()
            raise                              # permanent: never try another address
        except OSError as e:
            conn.close()
            watchdog.watch(None)
            if _at_deadline(deadline, watchdog):
                raise _DeadlineExceeded()
            last_error = e
    raise last_error or OSError("no address could be connected")


def _read_body(resp: http.client.HTTPResponse, sock: socket.socket, max_bytes: int,
               deadline: float, watchdog: _Watchdog) -> tuple[bytes, bool]:
    chunks: list[bytes] = []
    total = 0
    truncated = False
    while True:
        if resp.isclosed():
            # http.client closes the response (and the socket) once the framed
            # body is complete; never touch the socket after that
            break
        sock.settimeout(_time_left(deadline))
        data = resp.read1(min(_READ_CHUNK, max_bytes + 1 - total))
        if watchdog.fired:
            raise _DeadlineExceeded()          # a shutdown can look like EOF
        if not data:
            break
        chunks.append(data)
        total += len(data)
        if total > max_bytes:
            truncated = True
            break
    if watchdog.fired:
        raise _DeadlineExceeded()
    return b"".join(chunks)[:max_bytes], truncated


def _classify_http_status(status: int) -> str:
    return "transient" if status == 429 or status >= 500 else "permanent"


def safe_get(url: str, *, max_bytes: int = 750_000,
             timeout_s: float = DEFAULT_TIMEOUT_S,
             max_redirects: int = MAX_REDIRECTS,
             user_agent: str = "BeyondApp/0.1",
             accept: str = DEFAULT_ACCEPT,
             resolver: Optional[Resolver] = None,
             _policy: AddressPolicy = DEFAULT_POLICY) -> SafeResponse:
    """GET ``url`` under the rules in this module's docstring. Never raises for
    network or policy problems: the outcome is in the returned SafeResponse."""
    deadline = time.monotonic() + timeout_s
    resolver = resolver or DnsResolver()
    watchdog = _Watchdog(deadline)
    watchdog.start()
    current = url
    try:
        for hop in range(max_redirects + 1):
            target = validate_url(current, _policy)
            addresses = resolver.resolve(target.host, deadline)
            for address in addresses:
                if not is_allowed_ip(address, _policy):
                    raise BlockedDestination("blocked_address")
            conn = _connect(target, addresses, deadline, watchdog, _policy)
            try:
                sock = conn.sock
                sock.settimeout(_time_left(deadline))
                conn.request("GET", target.path, headers={
                    "User-Agent": user_agent, "Accept": accept,
                    "Accept-Encoding": "identity", "Connection": "close"})
                sock.settimeout(_time_left(deadline))
                resp = conn.getresponse()
                if watchdog.fired:
                    raise _DeadlineExceeded()
                status = resp.status
                location = resp.getheader("Location")
                if status in _REDIRECT_STATUSES and location:
                    if hop >= max_redirects:
                        raise BlockedDestination("too_many_redirects")
                    nxt = urljoin(current, location.strip())
                    if target.scheme == "https" and urlsplit(nxt).scheme.lower() == "http":
                        raise BlockedDestination("scheme_downgrade")
                    current = nxt
                    continue
                content_type = (resp.getheader("Content-Type") or "").split(";")[0].strip() or None
                if not 200 <= status < 300:
                    return SafeResponse(status=status, final_url=current,
                                        content_type=content_type,
                                        error=f"HTTP {status}",
                                        error_kind=_classify_http_status(status))
                encoding = (resp.getheader("Content-Encoding") or "").strip().lower()
                if encoding not in ("", "identity"):
                    return SafeResponse(status=status, final_url=current,
                                        content_type=content_type,
                                        error=f"unsupported content-encoding: {encoding[:40]}",
                                        error_kind="permanent")
                body, truncated = _read_body(resp, sock, max_bytes, deadline, watchdog)
                return SafeResponse(status=status, final_url=current,
                                    content_type=content_type, body=body,
                                    truncated=truncated)
            finally:
                watchdog.watch(None)
                conn.close()
        raise BlockedDestination("too_many_redirects")     # defensive; loop returns
    except BlockedDestination as e:
        return SafeResponse(error=f"blocked_destination: {e.rule}",
                            error_kind="permanent", blocked=True)
    except ResolveError as e:
        return SafeResponse(error=e.rule,
                            error_kind="transient" if e.transient else "permanent")
    except ssl.SSLCertVerificationError:
        return SafeResponse(error="tls_verification_failed", error_kind="permanent")
    except _DeadlineExceeded:
        return SafeResponse(error="deadline_exceeded", error_kind="transient")
    except (http.client.InvalidURL, ValueError) as e:
        if _at_deadline(deadline, watchdog):
            return SafeResponse(error="deadline_exceeded", error_kind="transient")
        return SafeResponse(error=f"invalid_request: {type(e).__name__}",
                            error_kind="permanent")
    except (OSError, http.client.HTTPException) as e:
        if _at_deadline(deadline, watchdog):
            return SafeResponse(error="deadline_exceeded", error_kind="transient")
        return SafeResponse(error=f"{type(e).__name__}: {str(e)[:120]}",
                            error_kind="transient")
    finally:
        watchdog.cancel()
