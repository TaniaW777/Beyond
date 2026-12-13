"""Phase 2B S1 — safe outbound HTTP (spec §11.1, §12.4).

No test reaches the internet: DNS is faked or served by a silent loopback
socket, and every server is a loopback thread started by the test. Loopback
destinations are allowed only through a test-built AddressPolicy.
"""
import functools
import inspect
import ipaddress
import socket
import ssl
import struct
import sys
import threading
import time

import dns.exception
import dns.resolver
import pytest

from backend.app.discovery import ofy
from backend.app.net import safe_http as sh
from backend.app.net.safe_http import (DEFAULT_POLICY, AddressPolicy,
                                       BlockedDestination, DnsResolver,
                                       ResolveError, SafeResponse,
                                       is_allowed_ip, safe_get, validate_url)
from backend.app.verification import fetcher as fetcher_module
from backend.app.verification.fetcher import SafeHttpFetcher

# conftest.py replaces time.sleep with a no-op for every test; the loopback
# servers below must really pause, so keep the real function (captured at
# import, before any fixture runs).
_REAL_SLEEP = time.sleep

# Test-only certificates (generated once with openssl for these tests; valid
# until 2126; the CA exists only here and signs only "pinned.test").
CA_PEM = """-----BEGIN CERTIFICATE-----
MIIBkjCCATigAwIBAgIUfsgMcTpba56nbYzq6Yth0PKL5CAwCgYIKoZIzj0EAwIw
JjEkMCIGA1UEAwwbQmV5b25kIFRlc3QgQ0EgKHRlc3RzIG9ubHkpMCAXDTI2MTEw
NzE2MzI1NVoYDzIxMjYxMDE0MTYzMjU1WjAmMSQwIgYDVQQDDBtCZXlvbmQgVGVz
dCBDQSAodGVzdHMgb25seSkwWTATBgcqhkjOPQIBBggqhkjOPQMBBwNCAAQtZwwo
RTNrcF5xL3Cgl9kzLSBTHfrf1bXcySY1akKwwVehcSlodMQg8gME3UNqJgEbuZdU
6SHyCWt2UDZXmF4Yo0IwQDAPBgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQEAwIB
BjAdBgNVHQ4EFgQUXwTXKZ8Uh2cmL97+iXarPV2VBHQwCgYIKoZIzj0EAwIDSAAw
RQIhANTAl6TsxVmL2AAR3/PKgDEljTRJZ5sHBGl1MFr3HlK+AiBJbcaBg9Q9vxMo
EyfoWw+3R4K9MhEtaoMFaXpI4WhRNA==
-----END CERTIFICATE-----
"""
LEAF_PEM = """-----BEGIN CERTIFICATE-----
MIIB0DCCAXWgAwIBAgIURsOfbR+YVeILxGnHi4Jur0aRXT0wCgYIKoZIzj0EAwIw
JjEkMCIGA1UEAwwbQmV5b25kIFRlc3QgQ0EgKHRlc3RzIG9ubHkpMCAXDTI2MTEw
NzE2MzI1NloYDzIxMjYxMDE0MTYzMjU2WjAWMRQwEgYDVQQDDAtwaW5uZWQudGVz
dDBZMBMGByqGSM49AgEGCCqGSM49AwEHA0IABNbyo5cQp/8wiWOb/FkrYqHntilx
rZzlJddGbIXJisCp5pAWtbdrTdiPlIh1B29ABVSQR2EscfNX2rWfTKMJ3hOjgY4w
gYswDAYDVR0TAQH/BAIwADAOBgNVHQ8BAf8EBAMCBaAwEwYDVR0lBAwwCgYIKwYB
BQUHAwEwFgYDVR0RBA8wDYILcGlubmVkLnRlc3QwHQYDVR0OBBYEFH7M7WEk4vPt
d1WwYrMxHXKZC1viMB8GA1UdIwQYMBaAFF8E1ymfFIdnJi/e/ol2qz1dlQR0MAoG
CCqGSM49BAMCA0kAMEYCIQCVnfV9V9sJKrEy2K+N0F8nXaeFBQe4umVo8ycTw/Kv
EwIhAP7vttnPAR/gkwq3fdmDTZ0uO9Snlz6lglxDNFOJSl+d
-----END CERTIFICATE-----
"""
LEAF_KEY = """-----BEGIN PRIVATE KEY-----
MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgaWsLkVa7SPUDf2W9
7ewWl/wN6ze4eIQcunyhJq6kYumhRANCAATW8qOXEKf/MIljm/xZK2Kh57Ypca2c
5SXXRmyFyYrAqeaQFrW3a03Yj5SIdQdvQAVUkEdhLHHzV9q1n0yjCd4T
-----END PRIVATE KEY-----
"""


# --- harness -------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _no_internet(monkeypatch):
    """Any outbound TCP/UDP connect must go to loopback."""
    real_connect = socket.socket.connect

    def guarded(self, address):
        host = address[0]
        if not ipaddress.ip_address(host.split("%", 1)[0]).is_loopback:
            raise AssertionError(f"test tried to reach non-loopback {host}")
        return real_connect(self, address)
    monkeypatch.setattr(socket.socket, "connect", guarded)


class FakeResolver:
    def __init__(self, table):
        self.table = table
        self.calls = []

    def resolve(self, host, deadline):
        self.calls.append(host)
        value = self.table[host]
        if isinstance(value, Exception):
            raise value
        if callable(value):
            return value(self.calls.count(host))
        return list(value)


def read_request(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            break
        data += chunk
    return data


def http_response(status=200, body=b"hello", headers=()):
    head = [f"HTTP/1.1 {status} X", f"Content-Length: {len(body)}", "Connection: close"]
    head += list(headers)
    return ("\r\n".join(head) + "\r\n\r\n").encode() + body


class LoopServer:
    """A loopback TCP (optionally TLS) server; ``handler(server, conn)`` serves
    one connection. Records accepted peers, raw requests and events."""

    def __init__(self, ip, handler, port=0, tls=None):
        family = socket.AF_INET6 if ":" in ip else socket.AF_INET
        self.sock = socket.socket(family, socket.SOCK_STREAM)
        self.sock.bind((ip, port))
        self.sock.listen(16)
        self.sock.settimeout(0.1)
        self.ip = ip
        self.port = self.sock.getsockname()[1]
        self.handler = handler
        self.tls = tls
        self.accepted = []
        self.requests = []
        self.events = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            try:
                conn, peer = self.sock.accept()
            except OSError:
                continue
            self.accepted.append(peer)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        try:
            conn.settimeout(10)
            if self.tls is not None:
                conn = self.tls.wrap_socket(conn, server_side=True)
            self.handler(self, conn)
        except Exception as e:
            self.events.setdefault("errors", []).append(repr(e))
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def close(self):
        self._stop.set()
        self.sock.close()
        self._thread.join(2)


def respond(status=200, body=b"hello", headers=()):
    def handler(srv, conn):
        srv.requests.append(read_request(conn))
        conn.sendall(http_response(status, body, headers))
    return handler


def by_path(routes):
    def handler(srv, conn):
        req = read_request(conn)
        srv.requests.append(req)
        path = req.split(b" ", 2)[1].decode() if b" " in req else "/"
        routes[path](srv, conn)
    return handler


def drip_forever(srv, conn, prefix):
    """Send ``prefix`` then one byte every 0.2 s until the client goes away;
    records when the server noticed the client's socket closing."""
    srv.events["start"] = time.monotonic()
    conn.sendall(prefix)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        _REAL_SLEEP(0.2)
        try:
            conn.sendall(b"a")
        except OSError:
            srv.events["closed_at"] = time.monotonic()
            return


def wait_for(predicate, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        _REAL_SLEEP(0.02)
    return predicate()


def policy(*ips, ports=(), ctx=None):
    return AddressPolicy(test_loopback=frozenset(ips), test_ports=frozenset(ports),
                         test_tls_context=ctx)


def target_and_decoy_ips():
    """Two distinct loopback addresses that can share a port."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind(("127.0.0.2", 0))
        return "127.0.0.2", "127.0.0.1"
    except OSError:
        if not socket.has_ipv6:
            pytest.skip("no second loopback address available")
        return "::1", "127.0.0.1"
    finally:
        probe.close()


@pytest.fixture()
def pair():
    """A target server and a decoy server on the same port, different
    loopback addresses."""
    target_ip, decoy_ip = target_and_decoy_ips()
    servers = []

    def make(handler, tls=None):
        target = LoopServer(target_ip, handler, tls=tls)
        decoy = LoopServer(decoy_ip, respond(body=b"DECOY"), port=target.port)
        servers.extend([target, decoy])
        return target, decoy
    yield make
    for s in servers:
        s.close()


@pytest.fixture()
def tls_files(tmp_path):
    ca = tmp_path / "ca.pem"
    leaf = tmp_path / "leaf.pem"
    key = tmp_path / "leaf.key"
    ca.write_text(CA_PEM)
    leaf.write_text(LEAF_PEM)
    key.write_text(LEAF_KEY)
    return ca, leaf, key


@pytest.fixture()
def tls_contexts(tls_files):
    ca, leaf, key = tls_files
    seen_sni = []
    server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_ctx.load_cert_chain(leaf, key)
    server_ctx.sni_callback = lambda sslobj, name, ctx: seen_sni.append(name)
    client_ctx = ssl.create_default_context(cafile=str(ca))   # same defaults as production
    return server_ctx, client_ctx, seen_sni


# --- policy cannot come from configuration --------------------------------------

def test_default_policy_is_production_and_not_configurable(monkeypatch):
    assert DEFAULT_POLICY == AddressPolicy()
    assert DEFAULT_POLICY.test_loopback == frozenset()
    assert DEFAULT_POLICY.test_ports == frozenset()
    assert DEFAULT_POLICY.test_tls_context is None
    assert inspect.signature(safe_get).parameters["_policy"].default is DEFAULT_POLICY
    for module in (sh, fetcher_module, ofy):
        source = inspect.getsource(module)
        assert "os.environ" not in source and "getenv" not in source
        assert "import os" not in source
    assert "_policy" not in inspect.getsource(fetcher_module)
    assert "_policy" not in inspect.getsource(ofy)
    assert set(inspect.signature(SafeHttpFetcher.__init__).parameters) == {
        "self", "timeout_s", "max_bytes", "transport"}
    # plausible environment switches change nothing
    for name in ("SAFE_HTTP_TEST_LOOPBACK", "BEYOND_ALLOW_LOOPBACK", "TEST_LOOPBACK"):
        monkeypatch.setenv(name, "127.0.0.1")
    assert not is_allowed_ip("127.0.0.1")
    with pytest.raises(BlockedDestination):
        validate_url("http://example.org:8080/")


def test_production_tls_context_verifies():
    ctx = sh._tls_context(DEFAULT_POLICY)
    assert ctx.check_hostname is True
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2


# --- step 1: URL rules -----------------------------------------------------------

@pytest.mark.parametrize("url", [
    "https://cafe.de/", "https://bad.cafe/x", "http://face.be",
    "https://xn--bcher-kva.example/", "https://bücher.example/",
    "https://www.example.org/a?b=c", "http://example.org:80/", "https://example.org:443/",
])
def test_url_allowed(url):
    target = validate_url(url)
    assert target.host == target.host.lower()


@pytest.mark.parametrize("url,rule", [
    ("ftp://example.org/file", "unsupported scheme: 'ftp'"),
    ("file:///etc/passwd", "unsupported scheme: 'file'"),
    ("javascript:alert(1)", "unsupported scheme: 'javascript'"),
    ("not a url at all", "unsupported scheme: ''"),
    ("http://user:pw@example.org/", "userinfo_not_allowed"),
    ("http://user@example.org/", "userinfo_not_allowed"),
    ("https://example.org:8443/", "non_default_port"),
    ("http://example.org:443/", "non_default_port"),
    ("http:///nohost", "missing_host"),
    ("http://localhost/", None), ("http://x.localhost/", "internal_hostname"),
    ("http://printer.local/", "internal_hostname"), ("http://intranet/", "single_label_name"),
    ("http://metadata/", None), ("http://metadata.google.internal/", "internal_hostname"),
    ("http://box.home.arpa/", "internal_hostname"), ("http://1.0.0.127.in-addr.arpa/", None),
    ("http://127.0.0.1/", "ip_literal"), ("http://2130706433/", "ip_literal"),
    ("http://0x7f.0.0.1/", "ip_literal"), ("http://017700000001/", "ip_literal"),
    ("http://127.1/", "ip_literal"), ("http://[::1]/", "ip_literal"),
    ("http://[::ffff:127.0.0.1]/", "ip_literal"), ("http://[fe80::1%25eth0]/", None),
    ("http://1.2.3.4/", "ip_literal"), ("http://host.123/", "numeric_tld"),
])
def test_url_refused(url, rule):
    with pytest.raises(BlockedDestination) as e:
        validate_url(url)
    if rule is not None:
        assert e.value.rule == rule


# --- step 3: address rules -------------------------------------------------------

@pytest.mark.parametrize("ip", [
    "127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254",
    "100.64.0.1", "0.0.0.0", "224.0.0.1", "240.0.0.1", "198.18.0.1", "192.0.0.1",
    "255.255.255.255", "::1", "::", "fe80::1", "fc00::1", "fd00:ec2::254", "ff02::1",
    "2001::1", "2001:db8::1", "::ffff:10.0.0.1", "::ffff:127.0.0.1",
    "64:ff9b::a00:1", "2002:a00:1::", "not-an-ip",
])
def test_address_refused(ip):
    assert not is_allowed_ip(ip)


@pytest.mark.parametrize("ip", ["8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"])
def test_address_allowed(ip):
    assert is_allowed_ip(ip)


@pytest.mark.parametrize("answers", [
    ["10.0.0.5"], ["93.184.216.34", "10.0.0.5"], ["169.254.169.254"], ["::1"],
])
def test_dns_answers_with_any_bad_address_are_refused_before_connecting(monkeypatch, answers):
    def no_connect(*a, **k):
        raise AssertionError("must not connect")
    monkeypatch.setattr(sh, "_open_socket", no_connect)
    r = safe_get("http://evil.example/", resolver=FakeResolver({"evil.example": answers}))
    assert r.blocked and r.error == "blocked_destination: blocked_address"
    assert r.error_kind == "permanent" and r.body == b"" and r.status is None


# --- step 2: DNS -------------------------------------------------------------------

class _Answer:
    def __init__(self, addresses):
        self.rrset = [type("RR", (), {"address": a})() for a in addresses] if addresses else None


def _factory_raising(exc_for, answers=None):
    class FakeDns:
        def __init__(self, configure=True):
            self.nameservers = []
            self.port = 53
            self.cache = "unset"

        def resolve(self, qname, rdtype, **kw):
            assert kw["search"] is False and 0 < kw["lifetime"] <= sh.DNS_QUERY_MAX_S
            assert qname.is_absolute()
            if rdtype in exc_for:
                raise exc_for[rdtype]
            return _Answer((answers or {}).get(rdtype))
    return FakeDns


@pytest.mark.parametrize("exc_for,rule,transient", [
    ({"A": dns.resolver.NXDOMAIN()}, "dns_nxdomain", False),
    ({"A": dns.resolver.NoAnswer(), "AAAA": dns.resolver.NoAnswer()}, "dns_no_address", False),
    ({"A": dns.exception.Timeout(timeout=0.5)}, "dns_timeout", True),
    ({"A": dns.resolver.NoNameservers()}, "dns_no_nameservers", True),
    ({"A": dns.resolver.NoResolverConfiguration()}, "dns_no_configuration", True),
])
def test_dns_failures_are_classified(exc_for, rule, transient):
    resolver = DnsResolver(resolver_factory=_factory_raising(exc_for))
    with pytest.raises(ResolveError) as e:
        resolver.resolve("example.org", time.monotonic() + 5)
    assert e.value.rule == rule and e.value.transient is transient


def test_dns_missing_configuration_fails_closed():
    def factory(configure=True):
        raise dns.resolver.NoResolverConfiguration()
    with pytest.raises(ResolveError) as e:
        DnsResolver(resolver_factory=factory).resolve("example.org", time.monotonic() + 5)
    assert e.value.rule == "dns_no_configuration" and e.value.transient


def test_dns_returns_a_and_aaaa_without_cache():
    made = []

    class Recording(_factory_raising({}, {"A": ["93.184.216.34"], "AAAA": ["2606:2800::1"]})):
        def __init__(self, configure=True):
            super().__init__(configure)
            made.append(self)
    addresses = DnsResolver(resolver_factory=Recording).resolve("example.org", time.monotonic() + 5)
    assert addresses == ["93.184.216.34", "2606:2800::1"]
    assert made[0].cache is None


def test_real_dnspython_lifetime_is_enforced():
    silent = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    silent.bind(("127.0.0.1", 0))
    try:
        resolver = DnsResolver(nameservers=["127.0.0.1"], port=silent.getsockname()[1])
        t0 = time.monotonic()
        with pytest.raises(ResolveError) as e:
            resolver.resolve("example.org", time.monotonic() + 0.5)
        assert time.monotonic() - t0 < 1.5
        assert e.value.transient
        t0 = time.monotonic()
        r = safe_get("http://example.org/", timeout_s=0.5, resolver=resolver)
        assert time.monotonic() - t0 < 1.5
        assert not r.ok and r.error_kind == "transient" and r.body == b""
    finally:
        silent.close()


# --- step 4: the real socket goes to the validated address ---------------------------

def test_real_socket_connects_to_validated_ip_only(pair, monkeypatch):
    target, decoy = pair(respond(body=b"TARGET"))
    peers = []
    real_open = sh._open_socket

    def recording(ip, port, timeout):
        sock = real_open(ip, port, timeout)
        peers.append(sock.getpeername()[0])
        return sock
    monkeypatch.setattr(sh, "_open_socket", recording)
    resolver = FakeResolver({"pinned.test": [target.ip]})
    r = safe_get(f"http://pinned.test:{target.port}/x", resolver=resolver,
                 _policy=policy(target.ip, decoy.ip, ports={target.port}))
    assert r.ok and r.body == b"TARGET"
    assert wait_for(lambda: len(target.accepted) == 1)
    assert decoy.accepted == []
    assert ipaddress.ip_address(peers[0]) == ipaddress.ip_address(target.ip)
    request = target.requests[0]
    assert request.startswith(b"GET /x HTTP/1.1\r\n")
    assert f"Host: pinned.test:{target.port}\r\n".encode() in request
    assert b"Accept-Encoding: identity\r\n" in request


def test_dns_rebinding_cannot_redirect_the_connection(pair):
    target, decoy = pair(respond(body=b"TARGET"))
    answers = lambda n: [target.ip] if n == 1 else [decoy.ip]   # noqa: E731
    resolver = FakeResolver({"pinned.test": answers})
    r = safe_get(f"http://pinned.test:{target.port}/", resolver=resolver,
                 _policy=policy(target.ip, decoy.ip, ports={target.port}))
    assert r.ok and r.body == b"TARGET"
    assert resolver.calls == ["pinned.test"]
    assert decoy.accepted == []


def test_proxy_environment_is_ignored(pair, monkeypatch):
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")
    target, decoy = pair(respond(body=b"TARGET"))
    r = safe_get(f"http://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}))
    assert r.ok and r.body == b"TARGET"
    assert len(target.accepted) == 1


# --- TLS -----------------------------------------------------------------------------

def test_tls_sni_hostname_and_host_header(pair, tls_contexts):
    server_ctx, client_ctx, seen_sni = tls_contexts
    target, decoy = pair(respond(body=b"SECURE"), tls=server_ctx)
    r = safe_get(f"https://pinned.test:{target.port}/s",
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}, ctx=client_ctx))
    assert r.ok and r.body == b"SECURE"
    assert seen_sni == ["pinned.test"]
    assert f"Host: pinned.test:{target.port}\r\n".encode() in target.requests[0]


def test_tls_certificate_for_another_name_is_refused(pair, tls_contexts):
    server_ctx, client_ctx, _ = tls_contexts
    target, decoy = pair(respond(body=b"SECURE"), tls=server_ctx)
    r = safe_get(f"https://other.test:{target.port}/",
                 resolver=FakeResolver({"other.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}, ctx=client_ctx))
    assert not r.ok and r.error == "tls_verification_failed"
    assert r.error_kind == "permanent" and r.body == b""


# --- redirects -------------------------------------------------------------------------

def redirect(location, status=302):
    return respond(status=status, body=b"", headers=(f"Location: {location}",))


def test_redirect_to_private_address_is_blocked(pair):
    target, decoy = pair(redirect("http://private.test/"))
    resolver = FakeResolver({"pinned.test": [target.ip], "private.test": ["10.0.0.5"]})
    r = safe_get(f"http://pinned.test:{target.port}/", resolver=resolver,
                 _policy=policy(target.ip, ports={target.port}))
    assert r.blocked and r.error == "blocked_destination: blocked_address"
    assert r.status is None and r.final_url is None and r.body == b""
    assert resolver.calls == ["pinned.test", "private.test"]


@pytest.mark.parametrize("location,rule", [
    ("ftp://pinned.test/file", "unsupported scheme: 'ftp'"),
    ("http://pinned.test:8443/", "non_default_port"),
    ("http://127.0.0.1/", "ip_literal"),
])
def test_redirect_targets_are_validated(pair, location, rule):
    target, decoy = pair(redirect(location))
    r = safe_get(f"http://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}))
    assert r.blocked and r.error == f"blocked_destination: {rule}" and r.body == b""


def test_https_to_http_downgrade_is_refused(pair, tls_contexts):
    server_ctx, client_ctx, _ = tls_contexts
    holder = {}
    target, decoy = pair(lambda srv, conn: redirect(
        f"http://pinned.test:{holder['port']}/")(srv, conn), tls=server_ctx)
    holder["port"] = target.port
    r = safe_get(f"https://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}, ctx=client_ctx))
    assert r.blocked and r.error == "blocked_destination: scheme_downgrade"


def test_more_than_three_redirects_are_refused(pair):
    target, decoy = pair(redirect("/again"))
    r = safe_get(f"http://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}))
    assert r.blocked and r.error == "blocked_destination: too_many_redirects"
    assert wait_for(lambda: len(target.accepted) == 4)


def test_relative_redirect_and_new_host_each_get_checked(pair):
    holder = {}
    routes = {
        "/start": lambda srv, conn: conn.sendall(http_response(302, b"", ("Location: /middle",))),
        "/middle": lambda srv, conn: conn.sendall(http_response(
            301, b"", (f"Location: http://second.test:{holder['port']}/final",))),
        "/final": lambda srv, conn: conn.sendall(http_response(200, b"DONE")),
    }
    target, decoy = pair(by_path(routes))
    holder["port"] = target.port
    resolver = FakeResolver({"pinned.test": [target.ip], "second.test": [target.ip]})
    r = safe_get(f"http://pinned.test:{target.port}/start", resolver=resolver,
                 _policy=policy(target.ip, ports={target.port}))
    assert r.ok and r.body == b"DONE"
    assert r.final_url == f"http://second.test:{target.port}/final"
    assert resolver.calls == ["pinned.test", "pinned.test", "second.test"]
    assert [req.split(b" ")[1] for req in target.requests] == [b"/start", b"/middle", b"/final"]


# --- total deadline and the watchdog --------------------------------------------------

def _assert_deadline(r, started, limit):
    assert time.monotonic() - started < limit
    assert not r.ok and r.error == "deadline_exceeded" and r.error_kind == "transient"
    assert r.body == b""


def test_watchdog_stops_slowly_dripped_headers_and_closes_socket(pair):
    target, decoy = pair(lambda srv, conn: (srv.requests.append(read_request(conn)),
                                            drip_forever(srv, conn, b"HTTP/1.1 200 OK\r\n")))
    t0 = time.monotonic()
    r = safe_get(f"http://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}), timeout_s=1.0,
                 _policy=policy(target.ip, ports={target.port}))
    _assert_deadline(r, t0, 1.5)
    # the server sees the real socket go away shortly after the deadline
    assert wait_for(lambda: "closed_at" in target.events, timeout=3)
    assert target.events["closed_at"] - t0 < 2.5


def test_watchdog_stops_a_stalled_tls_handshake_and_closes_socket(pair, tls_contexts):
    _, client_ctx, _ = tls_contexts

    def stall(srv, conn):                       # plain TCP: reads the ClientHello, never answers
        srv.events["hello"] = conn.recv(4096)
        conn.settimeout(10)
        try:
            data = conn.recv(4096)
            while data:
                data = conn.recv(4096)
        except OSError:
            pass
        srv.events["closed_at"] = time.monotonic()
    target, decoy = pair(stall)
    t0 = time.monotonic()
    r = safe_get(f"https://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}), timeout_s=1.0,
                 _policy=policy(target.ip, ports={target.port}, ctx=client_ctx))
    _assert_deadline(r, t0, 1.5)
    assert target.events.get("hello")             # a real handshake had started
    assert wait_for(lambda: "closed_at" in target.events, timeout=3)
    assert target.events["closed_at"] - t0 < 2.5


@pytest.mark.parametrize("headers", [
    "Content-Length: 100000\r\n",               # body framed by length
    "",                                         # body framed by connection close
])
def test_deadline_mid_body_returns_no_content(pair, headers):
    prefix = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n{headers}Connection: close\r\n\r\n<html>".encode()
    target, decoy = pair(lambda srv, conn: (read_request(conn), drip_forever(srv, conn, prefix)))
    t0 = time.monotonic()
    fetch = SafeHttpFetcher(timeout_s=1, transport=functools.partial(
        safe_get, resolver=FakeResolver({"pinned.test": [target.ip]}),
        _policy=policy(target.ip, ports={target.port}))).fetch
    result = fetch(f"http://pinned.test:{target.port}/")
    assert time.monotonic() - t0 < 1.5
    assert not result.ok and result.error == "deadline_exceeded" and result.text == ""


def test_whole_redirect_chain_shares_one_deadline(pair):
    def slow_redirect(srv, conn):
        read_request(conn)
        _REAL_SLEEP(0.4)
        conn.sendall(http_response(302, b"", ("Location: /next",)))
    target, decoy = pair(slow_redirect)
    t0 = time.monotonic()
    r = safe_get(f"http://pinned.test:{target.port}/",
                 resolver=FakeResolver({"pinned.test": [target.ip]}), timeout_s=1.0,
                 _policy=policy(target.ip, ports={target.port}))
    # 3 hops x 0.4 s would exceed 1 s: one shared deadline stops the chain
    _assert_deadline(r, t0, 1.5)


# --- no content from any failure; classification --------------------------------------

def _reset_mid_body(srv, conn):
    read_request(conn)
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\nConnection: close\r\n\r\n" + b"x" * 100)
    # linger on, 0 s: close() sends a reset (struct linger is 2 shorts on Windows)
    fmt = "HH" if sys.platform == "win32" else "ii"
    conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack(fmt, 1, 0))
    conn.close()


FAILURES = {
    "/404": (lambda s, c: c.sendall(http_response(404, b"<html>not found</html>")), "HTTP 404", "permanent"),
    "/429": (lambda s, c: c.sendall(http_response(429, b"<html>slow down</html>")), "HTTP 429", "transient"),
    "/503": (lambda s, c: c.sendall(http_response(503, b"<html>down</html>")), "HTTP 503", "transient"),
    "/gzip": (lambda s, c: c.sendall(http_response(200, b"\x1f\x8bgarbage", ("Content-Encoding: gzip",))),
              "unsupported content-encoding: gzip", "permanent"),
    "/reset": (None, None, "transient"),
    "/blocked-redirect": (lambda s, c: c.sendall(http_response(302, b"", ("Location: http://private.test/",))),
                          "blocked_destination: blocked_address", "permanent"),
}


@pytest.mark.parametrize("path", list(FAILURES))
def test_no_failure_ever_returns_content(pair, path):
    routes = {p: (h if h is not None else (lambda s, c: None)) for p, (h, _, _) in FAILURES.items()}
    target, decoy = pair(lambda srv, conn: (_reset_mid_body(srv, conn) if path == "/reset"
                                            else by_path(routes)(srv, conn)))
    resolver = FakeResolver({"pinned.test": [target.ip], "private.test": ["10.0.0.5"]})
    pol = policy(target.ip, ports={target.port})
    url = f"http://pinned.test:{target.port}{path}"
    r = safe_get(url, resolver=resolver, _policy=pol)
    _, error, kind = FAILURES[path]
    assert not r.ok and r.body == b"" and r.error_kind == kind
    if error is not None:
        assert r.error == error
    result = SafeHttpFetcher(transport=functools.partial(safe_get, resolver=resolver,
                                                         _policy=pol)).fetch(url)
    assert not result.ok and result.text == ""


def test_fetch_result_ok_requires_no_error():
    from backend.app.verification.fetcher import FetchResult
    assert not FetchResult(requested_url="u", status=200, error="x").ok
    assert not FetchResult(requested_url="u", status=200, blocked=True).ok
    assert FetchResult(requested_url="u", status=200).ok


def test_healthy_body_over_cap_is_truncated_not_failed(pair):
    target, decoy = pair(respond(body=b"y" * 5000))
    r = safe_get(f"http://pinned.test:{target.port}/", max_bytes=1000,
                 resolver=FakeResolver({"pinned.test": [target.ip]}),
                 _policy=policy(target.ip, ports={target.port}))
    assert r.ok and r.truncated and r.body == b"y" * 1000


def test_fetcher_default_transport_is_production_safe_get(monkeypatch):
    seen = {}

    def spy(url, **kw):
        seen.update(kw)
        return SafeResponse(error="x", error_kind="permanent")
    monkeypatch.setattr(fetcher_module, "safe_get", spy)
    SafeHttpFetcher().fetch("https://example.org/")
    assert "_policy" not in seen and "resolver" not in seen
    assert seen["timeout_s"] == 30 and seen["max_bytes"] == 750_000


# --- OFY http_get --------------------------------------------------------------------

def test_ofy_http_get_returns_text_for_ok(monkeypatch):
    monkeypatch.setattr(ofy, "safe_get", lambda url, **kw: SafeResponse(
        status=200, final_url=url, body=b"<rss>feed</rss>"))
    assert ofy.http_get("https://opportunitiesforyouth.org/feed/") == (200, "<rss>feed</rss>")


def test_ofy_http_get_retries_403_once(monkeypatch):
    calls = []

    def fake(url, **kw):
        calls.append(url)
        if len(calls) == 1:
            return SafeResponse(status=403, final_url=url, error="HTTP 403", error_kind="permanent")
        return SafeResponse(status=200, final_url=url, body=b"ok")
    monkeypatch.setattr(ofy, "safe_get", fake)
    assert ofy.http_get("https://opportunitiesforyouth.org/feed/") == (200, "ok")
    assert len(calls) == 2


def test_ofy_http_get_failures_carry_no_text(monkeypatch, pair):
    target, decoy = pair(redirect("http://private.test/"))
    monkeypatch.setattr(ofy, "safe_get", functools.partial(
        sh.safe_get, resolver=FakeResolver({"ofy.test": [target.ip], "private.test": ["10.0.0.5"]}),
        _policy=policy(target.ip, ports={target.port})))
    assert ofy.http_get(f"http://ofy.test:{target.port}/feed/") == (0, "")
    monkeypatch.setattr(ofy, "safe_get", lambda url, **kw: SafeResponse(
        status=404, final_url=url, error="HTTP 404", error_kind="permanent"))
    assert ofy.http_get("https://opportunitiesforyouth.org/feed/") == (404, "")
