from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.responses import ApiError
from app.security import decode_access_token


def get_current_user(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> User:
    """Return the user for the Bearer token, or raise 401."""
    if authorization is None:
        raise ApiError(401, "UNAUTHORIZED", "Authentication token is missing.")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise ApiError(401, "UNAUTHORIZED", "Authorization header must be 'Bearer <token>'.")

    token = parts[1]

    user_id = decode_access_token(token)
    if user_id is not None:
        user = db.get(User, user_id)
        if user is not None:
            return user

    # TEMPORARY: legacy mock tokens. Remove before final deployment.
    user = db.scalar(select(User).where(User.token == token))
    if user is None:
        raise ApiError(401, "UNAUTHORIZED", "Authentication token is invalid.")

    return user
