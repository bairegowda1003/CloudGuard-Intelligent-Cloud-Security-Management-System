"""
Lightweight, thread-safe, bounded sliding-window login rate limiter for CloudGuard
(LOCAL_SIMULATION).

Uses a process-ephemeral HMAC key to hash client IP and attempted principal
identifiers so raw credentials/emails are not stored in limiter buckets.
NOTE: In-memory rate limits reset on backend process restart and apply to a
single local demonstration worker.
"""

from collections import OrderedDict, deque
import hashlib
import hmac
import math
import secrets
import threading
import time

from app.core.config import settings

_MAX_RATE_LIMIT_BUCKETS = 2048
_EPHEMERAL_HMAC_KEY = secrets.token_bytes(32)

_rate_lock = threading.Lock()
_principal_buckets: OrderedDict[str, deque[float]] = OrderedDict()
_ip_buckets: OrderedDict[str, deque[float]] = OrderedDict()


def _hash_bucket_key(raw: str) -> str:
    return hmac.new(_EPHEMERAL_HMAC_KEY, raw.encode("utf-8"), hashlib.sha256).hexdigest()[:24]


def _prune_deque(dq: deque[float], cutoff: float) -> None:
    while dq and dq[0] <= cutoff:
        dq.popleft()


def _prune_ordered_buckets(buckets: OrderedDict[str, deque[float]], cutoff: float) -> None:
    empty_keys: list[str] = []
    for k, dq in buckets.items():
        _prune_deque(dq, cutoff)
        if not dq:
            empty_keys.append(k)
    for k in empty_keys:
        buckets.pop(k, None)
    while len(buckets) > _MAX_RATE_LIMIT_BUCKETS:
        buckets.popitem(last=False)


def check_login_rate_limit(
    *,
    client_ip: str,
    principal: str,
    max_attempts: int | None = None,
    window_seconds: int | None = None,
) -> tuple[bool, int]:
    """
    Check whether a login attempt should be throttled.
    Returns (blocked, retry_after_seconds).
    """
    limit = max_attempts if max_attempts is not None else settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS
    window = float(window_seconds if window_seconds is not None else settings.AUTH_RATE_LIMIT_WINDOW_SECONDS)
    ip_limit = max(limit * 3, limit)

    now = time.monotonic()
    cutoff = now - window
    principal_key = _hash_bucket_key(f"{client_ip}|{principal.strip().lower()}")
    ip_key = _hash_bucket_key(f"ip|{client_ip}")

    with _rate_lock:
        _prune_ordered_buckets(_principal_buckets, cutoff)
        _prune_ordered_buckets(_ip_buckets, cutoff)

        p_dq = _principal_buckets.get(principal_key)
        if p_dq and len(p_dq) >= limit:
            retry_after = max(1, int(math.ceil(window - (now - p_dq[0]))))
            return True, retry_after

        i_dq = _ip_buckets.get(ip_key)
        if i_dq and len(i_dq) >= ip_limit:
            retry_after = max(1, int(math.ceil(window - (now - i_dq[0]))))
            return True, retry_after

        return False, 0


def record_failed_login_attempt(
    *,
    client_ip: str,
    principal: str,
    window_seconds: int | None = None,
) -> None:
    """Record a failed login timestamp in both principal and IP sliding windows."""
    window = float(window_seconds if window_seconds is not None else settings.AUTH_RATE_LIMIT_WINDOW_SECONDS)
    now = time.monotonic()
    cutoff = now - window
    principal_key = _hash_bucket_key(f"{client_ip}|{principal.strip().lower()}")
    ip_key = _hash_bucket_key(f"ip|{client_ip}")

    with _rate_lock:
        _prune_ordered_buckets(_principal_buckets, cutoff)
        _prune_ordered_buckets(_ip_buckets, cutoff)

        p_dq = _principal_buckets.setdefault(principal_key, deque())
        p_dq.append(now)
        _principal_buckets.move_to_end(principal_key)

        i_dq = _ip_buckets.setdefault(ip_key, deque())
        i_dq.append(now)
        _ip_buckets.move_to_end(ip_key)

        while len(_principal_buckets) > _MAX_RATE_LIMIT_BUCKETS:
            _principal_buckets.popitem(last=False)
        while len(_ip_buckets) > _MAX_RATE_LIMIT_BUCKETS:
            _ip_buckets.popitem(last=False)


def reset_login_rate_limit(*, client_ip: str, principal: str) -> None:
    """Clear failed-attempt tracking for a principal after a successful login."""
    principal_key = _hash_bucket_key(f"{client_ip}|{principal.strip().lower()}")
    with _rate_lock:
        _principal_buckets.pop(principal_key, None)


def clear_login_rate_limits() -> None:
    """Reset all in-memory login rate-limit buckets (for isolated unit tests)."""
    with _rate_lock:
        _principal_buckets.clear()
        _ip_buckets.clear()
