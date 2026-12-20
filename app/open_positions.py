from typing import Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Interview, JobPosition, Question, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/open-positions", tags=["open-positions"])


class StartBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["text", "voice"] = "text"


def _public(position: JobPosition) -> dict:
    # ownerId is left out: candidates do not need to know which HR user created it
    return {
        "id": position.id,
        "title": position.title,
        "description": position.description,
        "questionCount": len(position.questions),
        "createdAt": position.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


@router.get("")
def list_open_positions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    positions = db.scalars(select(JobPosition).order_by(JobPosition.created_at.desc())).all()
    return success(
        "Open positions retrieved successfully.",
        [_public(p) for p in positions],
        {"total": len(positions)},
    )


@router.post("/{position_id}/interviews", status_code=201)
def start_interview(
    position_id: str,
    body: StartBody,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    position = db.get(JobPosition, position_id)
    if position is None:
        raise ApiError(404, "NOT_FOUND", "Job position not found.")

    interview = Interview(
        owner_id=user.id,
        job_position_id=position.id,
        job_title=position.title,
        job_description=position.description,
        mode=body.mode,
        status="ready",
    )
    db.add(interview)
    db.flush()  # assigns interview.id
    for i, q in enumerate(position.questions, start=1):
        db.add(Question(interview_id=interview.id, text=q.text, position=i))
    db.commit()
    db.refresh(interview)
    response.headers["Location"] = f"/api/v1/interviews/{interview.id}"
    return success("Interview created from job position.", interview.to_dict())