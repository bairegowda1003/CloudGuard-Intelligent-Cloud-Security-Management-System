from fastapi import APIRouter, Depends, HTTPException, status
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
def demo_login(payload: DemoLoginRequest, db: Session = Depends(get_db)) -> AuthLoginResponse:
    """
    Validate user credentials against the seeded SQLite account and issue a signed JWT.
    """
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demonstration credentials. Use the seeded local demo account.",
        )

    access_token, expires_in = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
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
def logout(current_user: User = Depends(get_current_user)) -> LogoutResponse:
    """Acknowledge client session termination for the authenticated user."""
    return LogoutResponse(detail=f"Signed out user {current_user.email} from local session.")
