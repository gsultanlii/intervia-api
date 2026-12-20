from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Interview, InterviewShare, JobPosition, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/interviews/{interview_id}/share", tags=["sharing"])


def _own_interview(db: Session, interview_id: str, user: User) -> Interview:
    """Only the candidate who owns the interview can share it (404 otherwise)."""
    interview = db.get(Interview, interview_id)
    if interview is None or interview.owner_id != user.id:
        raise ApiError(404, "NOT_FOUND", "Interview not found.")
    return interview


@router.put("")
def share_with_hr(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Share with the HR user who owns the job position. Repeating it changes nothing."""
    interview = _own_interview(db, interview_id, user)
    position = db.get(JobPosition, interview.job_position_id) if interview.job_position_id else None
    if position is None:
        raise ApiError(
            409, "CONFLICT", "Only interviews started from an HR job position can be shared."
        )
    if interview.share is None:
        db.add(InterviewShare(interview_id=interview.id, hr_id=position.owner_id))
        db.commit()
        db.refresh(interview)
    return success("Interview shared with the HR professional.", interview.to_dict())


@router.delete("")
def stop_sharing(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _own_interview(db, interview_id, user)
    if interview.share is None:
        raise ApiError(404, "NOT_FOUND", "This interview is not shared.")
    db.delete(interview.share)
    db.commit()
    db.refresh(interview)
    return success("Sharing stopped.", interview.to_dict())