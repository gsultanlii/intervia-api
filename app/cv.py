import io

from fastapi import APIRouter, Depends, File, UploadFile
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import CV, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/cvs", tags=["cvs"])

MAX_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 20000  # keeps later AI prompts cheap


def _extract_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ApiError(422, "UNREADABLE_PDF", "Password-protected PDFs are not supported.")
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except ApiError:
        raise
    except Exception:
        raise ApiError(422, "UNREADABLE_PDF", "The PDF could not be read.")
    text = text.strip()
    if not text:
        raise ApiError(
            422, "NO_TEXT_FOUND", "No text found. Scanned PDFs are not supported, upload a text-based PDF."
        )
    return text[:MAX_TEXT_CHARS]


def _get_own(db: Session, cv_id: str, user: User) -> CV:
    cv = db.get(CV, cv_id)
    if cv is None or cv.owner_id != user.id:
        raise ApiError(404, "NOT_FOUND", "CV not found.")
    return cv


@router.post("", status_code=201)
def upload_cv(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ApiError(413, "FILE_TOO_LARGE", "The file must be 5 MB or smaller.")
    if not data.startswith(b"%PDF"):
        raise ApiError(415, "UNSUPPORTED_FILE", "Only PDF files are accepted.")

    cv = CV(
        owner_id=user.id,
        filename=(file.filename or "cv.pdf")[:255],
        text=_extract_text(data),
    )
    db.add(cv)
    db.commit()
    db.refresh(cv)
    return success("CV uploaded successfully.", cv.to_dict())


@router.get("")
def list_cvs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cvs = db.scalars(
        select(CV).where(CV.owner_id == user.id).order_by(CV.created_at.desc())
    ).all()
    return success("CVs retrieved successfully.", [c.to_dict() for c in cvs])


@router.get("/{cv_id}")
def get_cv(cv_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success("CV retrieved successfully.", _get_own(db, cv_id, user).to_dict(include_text=True))


@router.delete("/{cv_id}")
def delete_cv(cv_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_get_own(db, cv_id, user))
    db.commit()
    return success("CV deleted successfully.", None)