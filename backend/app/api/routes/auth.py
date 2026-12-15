from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.database.session import get_db
from app.models import User
from app.schemas.common import (
    AuthLoginResponse,
    DemoLoginRequest,
    DemoUserOut,
    LogoutResponse,
)
from app.services.audit_service import record_audit_event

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
    Validate user credentials against the seeded SQLite account, record login
    success/failure audit events (without secrets), and issue a signed JWT.
    """
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            action="AUTH_LOGIN_FAILED",
            entity_type="AUTH_SESSION",
            entity_id=(normalized_email[:80] if normalized_email else "unknown"),
            description="Rejected local demonstration authentication attempt.",
            user_id=user.id if user is not None else None,
            status="FAILED",
            metadata={
                "failure_reason": "INVALID_CREDENTIALS",
                "attempted_principal": normalized_email[:120] if normalized_email else "unknown",
                "auth_method": "LOCAL_JWT",
            },
            request=request,
            actor_label=(user.full_name if user is not None else "Unauthenticated Client"),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demonstration credentials. Use the seeded local demo account.",
        )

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
    """Record session sign-out audit event and acknowledge client termination."""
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
        },
        request=request,
        actor_label=current_user.full_name,
    )
    return LogoutResponse(detail=f"Signed out user {current_user.email} from local session.")
