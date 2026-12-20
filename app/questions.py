from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai import generate_questions
from app.auth import get_current_user
from app.database import get_db
from app.interviews import _get_accessible
from app.models import CV, Question, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/interviews/{interview_id}/questions", tags=["questions"])


class GenerateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cvId: str
    count: int = Field(default=6, ge=3, le=10)


def _q(question: Question) -> dict:
    return {
        "id": question.id,
        "interviewId": question.interview_id,
        "text": question.text,
        "position": question.position,
    }


@router.post("/generate", status_code=201)
def generate(
    interview_id: str,
    body: GenerateBody,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _get_accessible(db, interview_id, user)
    if interview.job_position_id is not None:
        raise ApiError(
            409,
            "CONFLICT",
            "This interview uses the questions of an HR job position and cannot be regenerated.",
        )
    cv = db.get(CV, body.cvId)
    if cv is None or cv.owner_id != user.id:
        raise ApiError(404, "NOT_FOUND", "CV not found.")

    texts = generate_questions(interview.job_title, interview.job_description, cv.text, body.count)

    db.execute(delete(Question).where(Question.interview_id == interview.id))
    items = [Question(interview_id=interview.id, text=t, position=i + 1) for i, t in enumerate(texts)]
    db.add_all(items)
    db.commit()
    for item in items:
        db.refresh(item)
    return success("Questions generated successfully.", [_q(i) for i in items])


@router.get("")
def list_questions(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _get_accessible(db, interview_id, user)
    items = db.scalars(
        select(Question).where(Question.interview_id == interview.id).order_by(Question.position)
    ).all()
    return success("Questions retrieved successfully.", [_q(i) for i in items])