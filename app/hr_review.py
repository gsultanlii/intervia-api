from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.answers import _answer_dict
from app.database import get_db
from app.job_positions import require_hr
from app.models import HrEvaluation, Interview, InterviewShare, Question, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/hr", tags=["hr-review"])


class EvaluationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevance: int = Field(ge=1, le=5)
    structure: int = Field(ge=1, le=5)
    clarity: int = Field(ge=1, le=5)
    communication: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


def _get_shared(db: Session, interview_id: str, user: User) -> Interview:
    """The interview, only if its candidate shared it with this HR user (404 otherwise)."""
    share = db.scalar(
        select(InterviewShare).where(
            InterviewShare.interview_id == interview_id, InterviewShare.hr_id == user.id
        )
    )
    if share is None:
        raise ApiError(404, "NOT_FOUND", "Shared interview not found.")
    return share.interview


def _my_evaluation(db: Session, interview_id: str, user: User) -> HrEvaluation | None:
    return db.scalar(
        select(HrEvaluation).where(
            HrEvaluation.interview_id == interview_id, HrEvaluation.hr_id == user.id
        )
    )


@router.get("/candidates")
def list_candidates(db: Session = Depends(get_db), user: User = Depends(require_hr)):
    shares = db.scalars(
        select(InterviewShare)
        .where(InterviewShare.hr_id == user.id)
        .order_by(InterviewShare.created_at.desc())
    ).all()
    evaluated = set(
        db.scalars(select(HrEvaluation.interview_id).where(HrEvaluation.hr_id == user.id)).all()
    )
    items = []
    for share in shares:
        interview = share.interview
        items.append(
            {
                "interviewId": interview.id,
                "candidateName": interview.owner.name,
                "jobTitle": interview.job_title,
                "status": interview.status,
                "score": interview.score,
                "sharedAt": share.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "evaluated": interview.id in evaluated,
            }
        )
    return success("Shared interviews retrieved successfully.", items, {"total": len(items)})


@router.get("/shared-interviews/{interview_id}")
def get_shared_interview(
    interview_id: str, db: Session = Depends(get_db), user: User = Depends(require_hr)
):
    interview = _get_shared(db, interview_id, user)
    questions = db.scalars(
        select(Question).where(Question.interview_id == interview.id).order_by(Question.position)
    ).all()
    items = []
    for question in questions:
        answer = question.answers[-1] if question.answers else None
        items.append(
            {
                "id": question.id,
                "position": question.position,
                "text": question.text,
                "answer": _answer_dict(answer) if answer else None,
            }
        )
    evaluation = _my_evaluation(db, interview.id, user)
    return success(
        "Shared interview retrieved successfully.",
        {
            "interview": {
                "id": interview.id,
                "jobTitle": interview.job_title,
                "jobDescription": interview.job_description,
                "mode": interview.mode,
                "status": interview.status,
                "score": interview.score,
                "createdAt": interview.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            "candidateName": interview.owner.name,
            "questions": items,
            "evaluation": evaluation.to_dict() if evaluation else None,
        },
    )


@router.put("/shared-interviews/{interview_id}/evaluation")
def save_evaluation(
    interview_id: str,
    body: EvaluationBody,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    """Create or replace this HR user's evaluation. Repeating it is safe."""
    interview = _get_shared(db, interview_id, user)
    evaluation = _my_evaluation(db, interview.id, user)
    if evaluation is None:
        evaluation = HrEvaluation(interview_id=interview.id, hr_id=user.id)
        db.add(evaluation)
    evaluation.relevance = body.relevance
    evaluation.structure = body.structure
    evaluation.clarity = body.clarity
    evaluation.communication = body.communication
    evaluation.comment = body.comment.strip()
    evaluation.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(evaluation)
    return success("Evaluation saved successfully.", evaluation.to_dict())