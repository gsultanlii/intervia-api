from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.login_guard import record_failure, record_success
from app.models import User
from app.responses import ApiError
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class RegisterBody(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=72)
    role: str = Field(default="candidate", pattern="^(candidate|hr)$")


class LoginBody(BaseModel):
    email: str
    password: str = Field(max_length=72)


@router.post("/register", status_code=201)
def register(body: RegisterBody, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.")

    user = User(
        name=body.name.strip(),
        email=email,
        password_hash=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "message": "Account created successfully.",
        "data": {"user": user.to_dict(), "accessToken": create_access_token(user.id)},
    }


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))

    # same message for unknown email and wrong password
    if user is None or not user.password_hash or not verify_password(body.password, user.password_hash):
        record_failure(email)
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")

    record_success(email)
    return {
        "success": True,
        "message": "Logged in successfully.",
        "data": {"user": user.to_dict(), "accessToken": create_access_token(user.id)},
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {"success": True, "message": "Current user retrieved.", "data": current_user.to_dict()}