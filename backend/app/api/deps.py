from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenAuthenticationError, decode_access_token
from app.database.session import get_db
from app.models import User
from app.services.audit_service import (
    extract_safe_request_context,
    record_audit_event,
    should_coalesce_auth_failure,
)

# auto_error=False ensures missing credentials consistently return HTTP 401 (not 403).
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _record_auth_failure(
    db: Session,
    request: Request,
    *,
    action: str,
    event_status: str,
    failure_code: str,
    description: str,
) -> None:
    """
    Persist an auth/access failure audit event with 30-second bounded coalescing
    so repeated parallel 401 failures from the same client/path do not flood SQLite.
    """
    req_ctx = extract_safe_request_context(request)
    if should_coalesce_auth_failure(
        action=action,
        client_ip=req_ctx["client_ip"],
        normalized_path=req_ctx["request_path"],
    ):
        return

    try:
        record_audit_event(
            db,
            action=action,
            entity_type="AUTH_SESSION",
            entity_id=req_ctx["request_path"][:80],
            description=description,
            user_id=None,
            status=event_status,
            metadata={
                "failure_code": failure_code,
                "auth_method": "LOCAL_JWT",
            },
            request=request,
            actor_label="Unauthenticated Client",
        )
    except Exception:
        db.rollback()


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate the Bearer JWT (including revocation) and return the active User from SQLite."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        _record_auth_failure(
            db,
            request,
            action="AUTH_UNAUTHORIZED_ACCESS",
            event_status="DENIED",
            failure_code="MISSING_OR_INVALID_BEARER_HEADER",
            description="Blocked unauthenticated API access without a valid Bearer authorization header.",
        )
        raise _unauthorized("Authentication required.")

    token = credentials.credentials.strip()
    if not token:
        _record_auth_failure(
            db,
            request,
            action="AUTH_UNAUTHORIZED_ACCESS",
            event_status="DENIED",
            failure_code="EMPTY_BEARER_TOKEN",
            description="Blocked unauthenticated API access with an empty Bearer token.",
        )
        raise _unauthorized("Authentication required.")

    try:
        payload = decode_access_token(token)
    except TokenAuthenticationError as exc:
        if exc.code == "TOKEN_EXPIRED":
            _record_auth_failure(
                db,
                request,
                action="AUTH_TOKEN_EXPIRED",
                event_status="FAILED",
                failure_code="TOKEN_EXPIRED",
                description="Rejected API request using an expired JWT access token.",
            )
        elif exc.code == "TOKEN_REVOKED":
            _record_auth_failure(
                db,
                request,
                action="AUTH_TOKEN_REVOKED",
                event_status="DENIED",
                failure_code="TOKEN_REVOKED",
                description="Rejected API request using a revoked JWT access token.",
            )
        else:
            _record_auth_failure(
                db,
                request,
                action="AUTH_TOKEN_INVALID",
                event_status="FAILED",
                failure_code="TOKEN_INVALID",
                description="Rejected API request using an invalid or malformed JWT access token.",
            )
        raise _unauthorized(exc.detail) from exc

    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        _record_auth_failure(
            db,
            request,
            action="AUTH_TOKEN_INVALID",
            event_status="DENIED",
            failure_code="INACTIVE_OR_MISSING_ACCOUNT",
            description="Rejected API request for an inactive or non-existent account subject.",
        )
        raise _unauthorized("Authenticated user account is inactive or no longer exists.")

    request.state.auth_token_payload = payload
    return user
