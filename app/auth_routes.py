from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.emailer import send_verification_email
from app.login_guard import record_failure, record_success
from app.models import User
from app.responses import ApiError
from app.security import create_access_token, hash_password, verify_password
from app.verification import (
    CODE_TTL_MINUTES,
    MAX_ATTEMPTS,
    RESEND_COOLDOWN_SECONDS,
    codes_match,
    generate_code,
    hash_code,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class RegisterBody(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=72)
    role: str = Field(default="candidate", pattern="^(candidate|hr)$")


class LoginBody(BaseModel):
    email: str
    password: str = Field(max_length=72)


class VerifyBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    code: str = Field(pattern=r"^\d{6}$")


class ResendBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)


def _utcnow() -> datetime:
    # naive UTC, matches the TIMESTAMP (without time zone) columns
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _normalize(email: str) -> str:
    return email.strip().lower()


def _check_cooldown(user: User) -> None:
    if user.verification_sent_at is None:
        return
    elapsed = (_utcnow() - user.verification_sent_at).total_seconds()
    if elapsed < RESEND_COOLDOWN_SECONDS:
        wait = int(RESEND_COOLDOWN_SECONDS - elapsed) + 1
        raise ApiError(429, "RESEND_TOO_SOON", f"Please wait {wait} seconds before requesting a new code.")


def _issue_code(user: User, db: Session, background_tasks: BackgroundTasks) -> None:
    code = generate_code()
    now = _utcnow()
    user.verification_code_hash = hash_code(code)
    user.verification_expires_at = now + timedelta(minutes=CODE_TTL_MINUTES)
    user.verification_sent_at = now
    user.verification_attempts = 0
    db.commit()
    # send after the response is returned, so SMTP slowness does not block the request
    background_tasks.add_task(send_verification_email, user.email, user.name, code)


@router.post("/register", status_code=201)
def register(body: RegisterBody, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    email = _normalize(body.email)
    user = db.scalar(select(User).where(User.email == email))

    if user is not None:
        if user.is_verified:
            raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.")
        # Not verified yet: nobody has proven ownership of this email, so allow registering again
        _check_cooldown(user)
        user.name = body.name.strip()
        user.password_hash = hash_password(body.password)
        user.role = body.role
    else:
        user = User(
            name=body.name.strip(),
            email=email,
            password_hash=hash_password(body.password),
            role=body.role,
            is_verified=False,
        )
        db.add(user)

    _issue_code(user, db, background_tasks)

    return {
        "success": True,
        "message": "Account created. Enter the 6-digit code we sent to your email.",
        "data": {"email": email, "verificationRequired": True},
    }


@router.post("/verify")
def verify(body: VerifyBody, db: Session = Depends(get_db)):
    email = _normalize(body.email)
    user = db.scalar(select(User).where(User.email == email))

    if user is None:
        raise ApiError(400, "INVALID_CODE", "The verification code is incorrect.")
    if user.is_verified:
        raise ApiError(400, "ALREADY_VERIFIED", "This account is already verified. Please log in.")
    if user.verification_attempts >= MAX_ATTEMPTS:
        raise ApiError(429, "TOO_MANY_ATTEMPTS", "Too many wrong codes. Request a new code.")
    if (
        not user.verification_code_hash
        or user.verification_expires_at is None
        or user.verification_expires_at < _utcnow()
    ):
        raise ApiError(400, "CODE_EXPIRED", "The code has expired. Request a new code.")
    if not codes_match(body.code, user.verification_code_hash):
        user.verification_attempts += 1
        db.commit()
        raise ApiError(400, "INVALID_CODE", "The verification code is incorrect.")

    user.is_verified = True
    user.verification_code_hash = None
    user.verification_expires_at = None
    user.verification_attempts = 0
    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "message": "Email verified successfully.",
        "data": {"user": user.to_dict(), "accessToken": create_access_token(user.id)},
    }


@router.post("/resend")
def resend(body: ResendBody, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    email = _normalize(body.email)
    user = db.scalar(select(User).where(User.email == email))

    # same answer for unknown or already verified emails
    if user is not None and not user.is_verified:
        _check_cooldown(user)
        _issue_code(user, db, background_tasks)

    return {
        "success": True,
        "message": "If the account exists and is not verified, a new code has been sent.",
        "data": None,
    }


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    email = _normalize(body.email)
    user = db.scalar(select(User).where(User.email == email))

    # same message for unknown email and wrong password
    if user is None or not user.password_hash or not verify_password(body.password, user.password_hash):
        record_failure(email)
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")

    record_success(email)

    if not user.is_verified:
        raise ApiError(403, "EMAIL_NOT_VERIFIED", "Please verify your email first.")

    return {
        "success": True,
        "message": "Logged in successfully.",
        "data": {"user": user.to_dict(), "accessToken": create_access_token(user.id)},
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {"success": True, "message": "Current user retrieved.", "data": current_user.to_dict()}
