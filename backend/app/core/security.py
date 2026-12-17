"""
Cryptographic password hashing, JWT lifecycle, dummy timing hash, and
bounded in-memory JWT revocation store for CloudGuard (LOCAL_SIMULATION).

NOTE: In-memory token revocation is designed for a single-process local
demonstration server and resets if the backend restarts; a multi-worker
production deployment would require a shared persistent store (e.g., Redis/DB).
"""

from collections import OrderedDict
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import threading
import time
from typing import Any

import jwt

from app.core.config import settings

_MAX_REVOKED_TOKENS = 4096
_revocation_lock = threading.Lock()
_revoked_jti_expiries: OrderedDict[str, int] = OrderedDict()


class TokenAuthenticationError(Exception):
    """Raised when a bearer token is invalid, expired, or revoked."""

    def __init__(self, detail: str, code: str = "TOKEN_INVALID") -> None:
        super().__init__(detail)
        self.detail = detail
        self.code = code


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000
    )
    return f"pbkdf2_sha256${salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        algorithm, salt, expected_hex = stored_hash.split("$", 2)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000
    )
    return hmac.compare_digest(derived.hex(), expected_hex)


# Precomputed dummy PBKDF2-HMAC-SHA256 hash so missing/inactive accounts incur
# equivalent verification work to active accounts (prevents user-enumeration timing leaks).
_DUMMY_PASSWORD_HASH = hash_password("CloudGuard-Dummy-Timing-Verification-Secret!")


def verify_password_with_timing_protection(
    password: str,
    stored_hash: str | None,
    *,
    is_active: bool,
) -> bool:
    """Verify credentials while executing PBKDF2 even if user is missing or inactive."""
    if not stored_hash or not is_active:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        return False
    return verify_password(password, stored_hash)


def _purge_expired_revocations_locked(now_ts: int) -> None:
    expired = [jti for jti, exp_ts in _revoked_jti_expiries.items() if exp_ts <= now_ts]
    for jti in expired:
        _revoked_jti_expiries.pop(jti, None)


def revoke_token(jti: str, exp_timestamp: int) -> None:
    """Add a JWT identifier (jti) to the bounded in-memory revocation denylist."""
    clean_jti = jti.strip()
    if not clean_jti:
        return
    now_ts = int(time.time())
    if exp_timestamp <= now_ts:
        return
    with _revocation_lock:
        _purge_expired_revocations_locked(now_ts)
        _revoked_jti_expiries[clean_jti] = exp_timestamp
        _revoked_jti_expiries.move_to_end(clean_jti)
        while len(_revoked_jti_expiries) > _MAX_REVOKED_TOKENS:
            _revoked_jti_expiries.popitem(last=False)


def is_token_revoked(jti: str) -> bool:
    """Return True if the JWT identifier (jti) is actively revoked."""
    clean_jti = jti.strip()
    if not clean_jti:
        return True
    now_ts = int(time.time())
    with _revocation_lock:
        _purge_expired_revocations_locked(now_ts)
        exp_ts = _revoked_jti_expiries.get(clean_jti)
        return exp_ts is not None and exp_ts > now_ts


def clear_revoked_tokens_cache() -> None:
    """Reset the in-memory revocation cache (for isolated unit tests)."""
    with _revocation_lock:
        _revoked_jti_expiries.clear()


def create_access_token(
    *,
    user_id: int,
    email: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    lifetime = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    expires_at = now + lifetime
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_urlsafe(16),
    }
    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, int(lifetime.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a signed, unrevoked JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "iat", "type", "jti"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenAuthenticationError(
            "Authentication token has expired.",
            code="TOKEN_EXPIRED",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise TokenAuthenticationError(
            "Invalid authentication token.",
            code="TOKEN_INVALID",
        ) from exc

    if payload.get("type") != "access":
        raise TokenAuthenticationError("Invalid token type.", code="TOKEN_INVALID")

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.isdigit():
        raise TokenAuthenticationError("Invalid token subject.", code="TOKEN_INVALID")

    jti = payload.get("jti")
    if not isinstance(jti, str) or len(jti.strip()) < 8:
        raise TokenAuthenticationError("Invalid token identifier.", code="TOKEN_INVALID")

    if is_token_revoked(jti):
        raise TokenAuthenticationError(
            "Authentication token has been revoked.",
            code="TOKEN_REVOKED",
        )

    return payload
