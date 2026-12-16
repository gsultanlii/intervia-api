from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import JobPosition, PositionQuestion, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/job-positions", tags=["job-positions"])


class PositionBody(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=10, max_length=2000)


class QuestionBody(BaseModel):
    text: str = Field(min_length=5, max_length=500)


def require_hr(user: User = Depends(get_current_user)) -> User:
    if user.role != "hr":
        raise ApiError(403, "FORBIDDEN", "Only HR professionals can manage job positions.")
    return user


def _get_position(db: Session, position_id: str, user: User) -> JobPosition:
    """Return the position if it exists and belongs to the user, else 404."""
    position = db.get(JobPosition, position_id)
    if position is None or position.owner_id != user.id:
        raise ApiError(404, "NOT_FOUND", "Job position not found.")
    return position


@router.post("", status_code=201)
def create_position(
    body: PositionBody,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    position = JobPosition(
        owner_id=user.id, title=body.title.strip(), description=body.description.strip()
    )
    db.add(position)
    db.commit()
    db.refresh(position)
    response.headers["Location"] = f"/api/v1/job-positions/{position.id}"
    return success("Job position created successfully.", position.to_dict())


@router.get("")
def list_positions(db: Session = Depends(get_db), user: User = Depends(require_hr)):
    positions = db.scalars(
        select(JobPosition)
        .where(JobPosition.owner_id == user.id)
        .order_by(JobPosition.created_at.desc())
    ).all()
    return success(
        "Job positions retrieved successfully.",
        [p.to_dict() for p in positions],
        {"total": len(positions)},
    )


@router.get("/{position_id}")
def get_position(position_id: str, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    position = _get_position(db, position_id, user)
    return success("Job position retrieved successfully.", position.to_dict(include_questions=True))


@router.put("/{position_id}")
def update_position(
    position_id: str,
    body: PositionBody,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    position = _get_position(db, position_id, user)
    position.title = body.title.strip()
    position.description = body.description.strip()
    db.commit()
    db.refresh(position)
    return success("Job position updated successfully.", position.to_dict(include_questions=True))


@router.delete("/{position_id}")
def delete_position(position_id: str, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    position = _get_position(db, position_id, user)
    db.delete(position)
    db.commit()
    return success("Job position deleted successfully.")


@router.post("/{position_id}/questions", status_code=201)
def add_question(
    position_id: str,
    body: QuestionBody,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    position = _get_position(db, position_id, user)
    last = db.scalar(
        select(func.max(PositionQuestion.sort_order)).where(
            PositionQuestion.job_position_id == position.id
        )
    )
    question = PositionQuestion(
        job_position_id=position.id, text=body.text.strip(), sort_order=(last or 0) + 1
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return success("Question added successfully.", question.to_dict())


@router.delete("/{position_id}/questions/{question_id}")
def delete_question(
    position_id: str,
    question_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    position = _get_position(db, position_id, user)
    question = db.get(PositionQuestion, question_id)
    if question is None or question.job_position_id != position.id:
        raise ApiError(404, "NOT_FOUND", "Question not found.")
    db.delete(question)
    db.commit()
    return success("Question deleted successfully.")