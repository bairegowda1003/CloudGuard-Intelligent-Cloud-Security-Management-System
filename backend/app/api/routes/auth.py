from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import (
    check_login_rate_limit,
    record_failed_login_attempt,
    reset_login_rate_limit,
)
from app.core.security import (
    create_access_token,
    revoke_token,
    verify_password_with_timing_protection,
)
from app.database.session import get_db
from app.models import User
from app.schemas.common import (
    AuthLoginResponse,
    DemoLoginRequest,
    DemoUserOut,
    LogoutResponse,
)
from app.services.audit_service import (
    extract_safe_request_context,
    record_audit_event,
    should_coalesce_auth_failure,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_out(user: User) -> DemoUserOut:
    return DemoUserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        environment_mode=settings.ENVIRONMENT_MODE,
        is_demo=True,
    )


@router.post("/demo-login", response_model=AuthLoginResponse)
def demo_login(
    payload: DemoLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthLoginResponse:
    """
    Validate user credentials against the seeded SQLite account with sliding-window
    rate limiting, dummy PBKDF2 timing normalization, sanitized audit logging,
    and signed HS256 JWT issuance.
    """
    normalized_email = payload.email.strip().lower()
    req_ctx = extract_safe_request_context(request)
    client_ip = req_ctx["client_ip"]

    blocked, retry_after = check_login_rate_limit(
        client_ip=client_ip,
        principal=normalized_email,
    )
    if blocked:
        if not should_coalesce_auth_failure(
            action="AUTH_LOGIN_RATE_LIMITED",
            client_ip=client_ip,
            normalized_path=req_ctx["request_path"],
        ):
            record_audit_event(
                db,
                action="AUTH_LOGIN_RATE_LIMITED",
                entity_type="AUTH_SESSION",
                entity_id=(normalized_email[:80] if normalized_email else "unknown"),
                description="Throttled local demonstration login attempts after exceeding rate limit.",
                user_id=None,
                status="DENIED",
                metadata={
                    "failure_code": "RATE_LIMIT_EXCEEDED",
                    "retry_after_seconds": retry_after,
                    "attempted_principal": normalized_email[:120] if normalized_email else "unknown",
                    "auth_method": "LOCAL_JWT",
                },
                request=request,
                actor_label="Unauthenticated Client",
            )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed authentication attempts. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(User.email == normalized_email).first()
    is_valid = verify_password_with_timing_protection(
        payload.password,
        user.password_hash if user is not None else None,
        is_active=bool(user and user.is_active),
    )
    if not is_valid or user is None:
        record_failed_login_attempt(
            client_ip=client_ip,
            principal=normalized_email,
        )
        record_audit_event(
            db,
            action="AUTH_LOGIN_FAILED",
            entity_type="AUTH_SESSION",
            entity_id=(normalized_email[:80] if normalized_email else "unknown"),
            description="Rejected local demonstration authentication attempt.",
            user_id=None,
            status="FAILED",
            metadata={
                "failure_reason": "INVALID_CREDENTIALS",
                "attempted_principal": normalized_email[:120] if normalized_email else "unknown",
                "auth_method": "LOCAL_JWT",
            },
            request=request,
            actor_label="Unauthenticated Client",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demonstration credentials. Use the seeded local demo account.",
        )

    reset_login_rate_limit(client_ip=client_ip, principal=normalized_email)
    access_token, expires_in = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    record_audit_event(
        db,
        action="AUTH_LOGIN_SUCCESS",
        entity_type="AUTH_SESSION",
        entity_id=f"user-{user.id}",
        description=f"Authenticated local demonstration session for {user.email}.",
        user_id=user.id,
        status="SUCCESS",
        metadata={
            "role": user.role,
            "auth_method": "LOCAL_JWT",
        },
        request=request,
        actor_label=user.full_name,
    )
    return AuthLoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        user=_to_user_out(user),
    )


@router.get("/me", response_model=DemoUserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> DemoUserOut:
    """Verify the active Bearer token and return the authenticated user profile."""
    return _to_user_out(current_user)


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """
    Revoke the current JWT in the bounded in-memory denylist and record
    session sign-out audit event without logging raw tokens.
    """
    token_payload = getattr(request.state, "auth_token_payload", None)
    token_revoked = False
    if isinstance(token_payload, dict):
        jti = token_payload.get("jti")
        exp = token_payload.get("exp")
        if isinstance(jti, str) and isinstance(exp, int):
            revoke_token(jti, exp)
            token_revoked = True

    record_audit_event(
        db,
        action="AUTH_LOGOUT",
        entity_type="AUTH_SESSION",
        entity_id=f"user-{current_user.id}",
        description=f"Signed out local demonstration session for {current_user.email}.",
        user_id=current_user.id,
        status="SUCCESS",
        metadata={
            "role": current_user.role,
            "auth_method": "LOCAL_JWT",
            "revocation_applied": token_revoked,
        },
        request=request,
        actor_label=current_user.full_name,
    )
    return LogoutResponse(detail=f"Signed out user {current_user.email} from local session.")
