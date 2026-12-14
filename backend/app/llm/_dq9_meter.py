"""Temporary M5 DQ9 outgoing Groq HTTP call meter and Q8 schema observer.

Active ONLY when ``BEYOND_DQ9_LOG_DIR`` is set in the environment. Thread-safe,
persists atomic counts/logs outside the repository, enforces the hard call
ceiling before ``urllib.request.urlopen`` executes, and captures one redacted
JSON structure summary for ``browser_search`` (Q8) with zero secrets or PII.
"""
from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_LOCK = threading.Lock()
DEFAULT_MAX_CALLS = 30


def _active_log_dir() -> Path | None:
    raw = os.environ.get("BEYOND_DQ9_LOG_DIR", "").strip()
    if not raw:
        return None
    path = Path(raw)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _max_calls() -> int:
    raw = os.environ.get("BEYOND_DQ9_MAX_CALLS", "").strip()
    if not raw:
        return DEFAULT_MAX_CALLS
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_MAX_CALLS


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=f"{path.stem}_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _append_event(log_dir: Path, event: dict[str, Any]) -> None:
    with (log_dir / "dq9_calls.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, sort_keys=True) + "\n")


def reserve_groq_call(channel: str, model: str, *, ceiling_error: Exception) -> None:
    """Atomically reserve 1 outgoing Groq HTTP request slot or raise ``ceiling_error``.

    Called strictly at the ``urllib.request.urlopen`` boundary so every actual
    outgoing HTTP attempt (initial, repair, bounded retry, or failover) counts
    once, and zero retries trigger after the ceiling is reached.
    """
    log_dir = _active_log_dir()
    if log_dir is None:
        return

    limit = _max_calls()
    count_path = log_dir / "dq9_call_count.json"
    now = datetime.now(timezone.utc).isoformat()

    with _LOCK:
        total = 0
        if count_path.exists():
            try:
                loaded = json.loads(count_path.read_text(encoding="utf-8"))
                total = int(loaded.get("total_calls", 0))
            except Exception:
                total = 0

        if total >= limit:
            _append_event(log_dir, {
                "ts": now,
                "event": "blocked_at_ceiling",
                "channel": channel,
                "model": model,
                "total_calls": total,
                "limit": limit,
            })
            logger.warning(
                "DQ9 Groq call BLOCKED at hard ceiling (%d/%d) channel=%s model=%s",
                total, limit, channel, model,
            )
            raise ceiling_error

        total += 1
        _write_json_atomic(count_path, {
            "total_calls": total,
            "limit": limit,
            "updated_at": now,
        })
        _append_event(log_dir, {
            "seq": total,
            "ts": now,
            "event": "outgoing_request",
            "channel": channel,
            "model": model,
            "total_after": total,
            "limit": limit,
        })
        logger.info(
            "DQ9 Groq call #%d/%d channel=%s model=%s",
            total, limit, channel, model,
        )


def _summarize_structure(value: Any, *, depth: int = 0) -> Any:
    """Return recursive JSON schema summary without retaining raw sensitive values."""
    if depth > 8:
        return {"type": type(value).__name__, "truncated_depth": True}
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "bool"}
    if isinstance(value, int):
        return {"type": "int"}
    if isinstance(value, float):
        return {"type": "float"}
    if isinstance(value, str):
        return {
            "type": "str",
            "length": len(value),
            "has_url": ("http://" in value or "https://" in value),
            "has_json_fence": ("```" in value),
            "has_citation_marker": ("\u3010" in value or "\u2020" in value),
        }
    if isinstance(value, list):
        return {
            "type": "list",
            "length": len(value),
            "item_schemas": [_summarize_structure(item, depth=depth + 1) for item in value[:5]],
        }
    if isinstance(value, dict):
        return {
            "type": "object",
            "keys": sorted(str(k) for k in value.keys()),
            "fields": {
                str(k): _summarize_structure(v, depth=depth + 1)
                for k, v in value.items()
            },
        }
    return {"type": type(value).__name__}


def capture_q8_structure(data: Any) -> None:
    """Save the redacted schema of the first live browser_search response outside Git."""
    log_dir = _active_log_dir()
    if log_dir is None:
        return

    out_path = log_dir / "q8_browser_search_structure.json"
    with _LOCK:
        if out_path.exists():
            return
        summary = {
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "redacted": True,
            "structure": _summarize_structure(data),
        }
        _write_json_atomic(out_path, summary)
        logger.info("DQ9 Q8 redacted browser_search schema saved to %s", out_path.name)
