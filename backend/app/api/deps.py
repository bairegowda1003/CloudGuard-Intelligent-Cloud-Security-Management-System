from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenAuthenticationError, decode_access_token
from app.database.session import get_db
from app.models import User

# auto_error=False ensures missing credentials consistently return HTTP 401 (not 403).
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate the Bearer JWT and return the active authenticated User from SQLite."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Authentication required.")

    token = credentials.credentials.strip()
    if not token:
        raise _unauthorized("Authentication required.")

    try:
        payload = decode_access_token(token)
    except TokenAuthenticationError as exc:
        raise _unauthorized(exc.detail) from exc

    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise _unauthorized("Authenticated user account is inactive or no longer exists.")

    return user
