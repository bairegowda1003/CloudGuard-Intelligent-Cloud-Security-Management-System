"""
Centralized security audit event service for CloudGuard (LOCAL_SIMULATION).

Provides:
- Uniform AuditLog creation with pre-persistence recursive metadata sanitization
  and regex-based JWT/Bearer redaction.
- Safe request metadata capture (client IP via request.client.host without trusting
  spoofable X-Forwarded-For headers, normalized path without query strings, HTTP method,
  and truncated User-Agent).
- Read-time metadata sanitization and anonymous actor resolution helpers.
- Thread-safe, bounded in-memory coalescing (30-second cooldown) for repeated
  401 authentication/authorization failures to prevent SQLite log flooding.
  NOTE: This local single-process in-memory cooldown cache resets when the backend restarts.
"""

from collections import OrderedDict
from datetime import datetime, timezone
import json
import re
import threading
import time
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import AuditLog, User

AUTH_FAILURE_COOLDOWN_SECONDS = 30.0
_COALESCE_MAX_ENTRIES = 1024

SENSITIVE_METADATA_KEY_PARTS = (
    "password",
    "password_hash",
    "secret",
    "token",
    "jwt",
    "bearer",
    "authorization",
    "credential",
    "passphrase",
    "session_id",
    "api_key",
    "x-api-key",
    "x_api_key",
    "private_key",
    "hash",
    "cookie",
)

_JWT_PATTERN = re.compile(
    r"\beyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}(?:\.[A-Za-z0-9_-]*)?\b"
)
_BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")
_AUTH_HEADER_PATTERN = re.compile(
    r"(?i)\b(authorization\s*[:=]\s*)(?:basic|digest|token|key)\s+[^\s,;]+"
)

_coalesce_lock = threading.Lock()
_failure_cooldown_cache: OrderedDict[tuple[str, str, str], float] = OrderedDict()


def as_utc_datetime(dt: datetime | None) -> datetime:
    """Normalize SQLite naive/aware datetimes to timezone-aware UTC."""
    if dt is None:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def redact_sensitive_text(text: str) -> str:
    """Scrub embedded JWTs, Bearer tokens, and Authorization credentials from text."""
    if not text:
        return ""
    scrubbed = _JWT_PATTERN.sub("[REDACTED_JWT]", text)
    scrubbed = _BEARER_PATTERN.sub("Bearer [REDACTED]", scrubbed)
    scrubbed = _AUTH_HEADER_PATTERN.sub(r"\1[REDACTED]", scrubbed)
    return scrubbed


def _is_sensitive_key(key: str) -> bool:
    key_lower = key.lower()
    key_normalized = key_lower.replace("-", "_")
    return any(
        part in key_lower or part in key_normalized
        for part in SENSITIVE_METADATA_KEY_PARTS
    )


def sanitize_audit_metadata(data: Any) -> Any:
    """Recursively remove sensitive keys and scrub JWT/Bearer values from metadata."""
    if isinstance(data, dict):
        cleaned: dict[str, Any] = {}
        for key, value in data.items():
            key_str = str(key)
            if _is_sensitive_key(key_str):
                continue
            cleaned[key_str] = sanitize_audit_metadata(value)
        return cleaned
    if isinstance(data, list):
        return [sanitize_audit_metadata(item) for item in data]
    if isinstance(data, tuple):
        return [sanitize_audit_metadata(item) for item in data]
    if isinstance(data, str):
        return redact_sensitive_text(data)
    return data


def safe_parse_and_sanitize_metadata(raw_json: str | None) -> dict[str, Any]:
    """Parse stored JSON metadata safely and sanitize before returning to API callers."""
    if not raw_json:
        return {}
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError:
        return {}
    if not isinstance(parsed, dict):
        parsed = {"value": parsed}
    sanitized = sanitize_audit_metadata(parsed)
    return sanitized if isinstance(sanitized, dict) else {}


def normalize_request_path(raw_path: str | None) -> str:
    """Return a clean URL path stripped of query strings and URL fragments."""
    if not raw_path:
        return "/"
    path_only = raw_path.split("?", 1)[0].split("#", 1)[0].strip()
    if not path_only:
        return "/"
    return path_only[:256]


def extract_safe_request_context(request: Request | None) -> dict[str, Any]:
    """
    Extract non-sensitive HTTP request context for audit trails.
    Uses request.client.host directly and intentionally ignores X-Forwarded-For
    so unvalidated proxy headers cannot spoof client IP addresses.
    """
    if request is None:
        return {
            "client_ip": "internal",
            "http_method": "INTERNAL",
            "request_path": "/",
            "user_agent": "internal",
        }

    client_ip = (
        request.client.host
        if request.client is not None and request.client.host
        else "unknown"
    )
    http_method = (request.method or "GET").upper()
    request_path = normalize_request_path(request.url.path if request.url else "/")
    raw_ua = (request.headers.get("user-agent") or "").strip()
    safe_ua = redact_sensitive_text(raw_ua)[:160] or "unknown"

    return {
        "client_ip": client_ip[:64],
        "http_method": http_method[:16],
        "request_path": request_path,
        "user_agent": safe_ua,
    }


UNAUTHENTICATED_AUTH_ACTIONS = frozenset(
    {
        "AUTH_LOGIN_FAILED",
        "AUTH_LOGIN_RATE_LIMITED",
        "AUTH_TOKEN_INVALID",
        "AUTH_TOKEN_EXPIRED",
        "AUTH_TOKEN_REVOKED",
        "AUTH_UNAUTHORIZED_ACCESS",
    }
)


def resolve_audit_actor(
    user: User | None,
    metadata: dict[str, Any] | None = None,
    *,
    action: str | None = None,
    default_system: str = "System",
) -> tuple[str, str | None]:
    """
    Resolve display actor name & optional email without falsely attributing
    unauthenticated, rejected, or anonymous audit events to an authenticated user or 'System'.
    """
    if action and action.strip().upper() in UNAUTHENTICATED_AUTH_ACTIONS:
        return "Unauthenticated Client", None
    if user is not None:
        return user.full_name, user.email
    if isinstance(metadata, dict):
        actor_label = metadata.get("actor_label")
        if isinstance(actor_label, str) and actor_label.strip():
            return actor_label.strip(), None
    return default_system, None


def should_coalesce_auth_failure(
    *,
    action: str,
    client_ip: str,
    normalized_path: str,
    cooldown_seconds: float = AUTH_FAILURE_COOLDOWN_SECONDS,
) -> bool:
    """
    Bounded, thread-safe in-memory coalescing for repeated 401 auth/access failures.
    Prevents parallel client requests or repeated probes from flooding SQLite.
    NOTE: In-memory cache is local to this process and resets on backend restart.
    """
    key = (action.upper(), client_ip, normalized_path)
    now = time.monotonic()

    with _coalesce_lock:
        # Purge expired entries from the oldest side
        expired_keys = [
            cached_key
            for cached_key, ts in _failure_cooldown_cache.items()
            if (now - ts) >= cooldown_seconds
        ]
        for expired_key in expired_keys:
            _failure_cooldown_cache.pop(expired_key, None)

        last_seen = _failure_cooldown_cache.get(key)
        if last_seen is not None and (now - last_seen) < cooldown_seconds:
            return True

        _failure_cooldown_cache[key] = now
        _failure_cooldown_cache.move_to_end(key)
        while len(_failure_cooldown_cache) > _COALESCE_MAX_ENTRIES:
            _failure_cooldown_cache.popitem(last=False)
        return False


def clear_auth_failure_coalesce_cache() -> None:
    """Reset the in-memory failure cooldown cache (for unit tests)."""
    with _coalesce_lock:
        _failure_cooldown_cache.clear()


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    description: str,
    user_id: int | None = None,
    status: str = "SUCCESS",
    metadata: dict[str, Any] | None = None,
    request: Request | None = None,
    actor_label: str | None = None,
    created_at: datetime | None = None,
    commit: bool = True,
) -> AuditLog:
    """
    Sanitize and persist an AuditLog record in SQLite.
    Sensitive keys and embedded JWT/Bearer strings are scrubbed before persistence.
    """
    payload_meta: dict[str, Any] = dict(metadata or {})
    payload_meta.setdefault("status", status)
    payload_meta.setdefault("simulated", True)
    if actor_label:
        payload_meta.setdefault("actor_label", actor_label)
    if request is not None:
        req_ctx = extract_safe_request_context(request)
        for k, v in req_ctx.items():
            payload_meta.setdefault(k, v)

    sanitized_meta = sanitize_audit_metadata(payload_meta)
    safe_description = redact_sensitive_text(description)
    ts = as_utc_datetime(created_at) if created_at is not None else datetime.now(timezone.utc)

    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id[:80],
        description=safe_description,
        metadata_json=json.dumps(sanitized_meta),
        created_at=ts,
    )
    db.add(entry)
    if commit:
        db.commit()
    return entry
