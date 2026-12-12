from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import verify_password
from app.database.session import get_db
from app.models import User
from app.schemas.common import DemoLoginRequest, DemoUserOut

router = APIRouter(prefix="/auth", tags=["Demo Auth"])


@router.post("/demo-login", response_model=DemoUserOut)
def demo_login(payload: DemoLoginRequest, db: Session = Depends(get_db)) -> DemoUserOut:
    """
    Phase 1 local demonstration login endpoint.
    Validates credentials against the locally seeded demonstration user in SQLite.
    Not intended as production authentication.
    """
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demonstration credentials. Use the seeded local demo account.",
        )

    return DemoUserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        environment_mode=settings.ENVIRONMENT_MODE,
        is_demo=True,
    )
