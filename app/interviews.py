from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Interview, User
from app.responses import ApiError, success
from app.schemas import InterviewCreate, InterviewUpdate

router = APIRouter(prefix="/api/v1/interviews", tags=["interviews"])


def _get_accessible(db: Session, interview_id: str, user: User) -> Interview:
    """404 for missing AND for other users' interviews (hides existence)."""
    interview = db.get(Interview, interview_id)
    if interview is None or (user.role != "admin" and interview.owner_id != user.id):
        raise ApiError(404, "NOT_FOUND", "Interview not found.")
    return interview


@router.get("")
def list_interviews(
    page: int = Query(1, ge=1),
    perPage: int = Query(10, ge=1, le=100),
    status: Optional[Literal["ready", "in_progress", "completed"]] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(Interview)
    if user.role != "admin":
        query = query.where(Interview.owner_id == user.id)
    if status:
        query = query.where(Interview.status == status)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Interview.created_at).offset((page - 1) * perPage).limit(perPage)
    ).all()
    return success(
        "Interviews retrieved successfully.",
        [i.to_dict() for i in items],
        meta={"total": total, "page": page, "perPage": perPage},
    )


@router.get("/{interview_id}")
def get_interview(
    interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    interview = _get_accessible(db, interview_id, user)
    return success("Interview retrieved successfully.", interview.to_dict())


@router.post("", status_code=201)
def create_interview(
    body: InterviewCreate,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = Interview(
        owner_id=user.id,
        job_title=body.jobTitle,
        job_description=body.jobDescription,
        mode=body.mode,
        status="ready",
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    response.headers["Location"] = f"/api/v1/interviews/{interview.id}"
    return success("Interview created successfully.", interview.to_dict())


@router.put("/{interview_id}")
def update_interview(
    interview_id: str,
    body: InterviewUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _get_accessible(db, interview_id, user)
    if interview.status == "completed":
        raise ApiError(409, "CONFLICT", "A completed interview cannot be modified.")
    interview.job_title = body.jobTitle
    interview.job_description = body.jobDescription
    interview.mode = body.mode
    interview.status = body.status
    interview.score = body.score
    db.commit()
    db.refresh(interview)
    return success("Interview updated successfully.", interview.to_dict())


@router.delete("/{interview_id}")
def delete_interview(
    interview_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    interview = _get_accessible(db, interview_id, user)
    db.delete(interview)
    db.commit()
    return success("Interview deleted successfully.", None)