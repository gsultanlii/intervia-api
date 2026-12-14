import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai import evaluate_answer
from app.auth import get_current_user
from app.database import get_db
from app.interviews import _get_accessible
from app.models import Answer, Feedback, Question, User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1/interviews/{interview_id}", tags=["answers"])


class AnswerBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=10, max_length=5000)


def _feedback_dict(fb: Feedback | None) -> dict | None:
    if fb is None:
        return None
    try:
        extra = json.loads(fb.comments or "{}")
    except ValueError:
        extra = {}
    return {
        "relevance": fb.relevance,
        "structure": fb.structure,
        "clarity": fb.clarity,
        "summary": extra.get("summary", ""),
        "strengths": extra.get("strengths", []),
        "improvements": extra.get("improvements", []),
    }


def _answer_dict(answer: Answer) -> dict:
    return {
        "id": answer.id,
        "questionId": answer.question_id,
        "text": answer.text,
        "createdAt": answer.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "feedback": _feedback_dict(answer.feedback),
    }


def _interview_answers(db: Session, interview_id: str) -> list[Answer]:
    return db.scalars(
        select(Answer)
        .join(Question, Answer.question_id == Question.id)
        .where(Question.interview_id == interview_id)
        .order_by(Question.position)
    ).all()


@router.post("/questions/{question_id}/answer", status_code=201)
def submit_answer(
    interview_id: str,
    question_id: int,
    body: AnswerBody,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _get_accessible(db, interview_id, user)
    question = db.get(Question, question_id)
    if question is None or question.interview_id != interview.id:
        raise ApiError(404, "NOT_FOUND", "Question not found.")

    # Evaluate first: if the AI fails, the previous answer is kept.
    result = evaluate_answer(interview.job_title, question.text, body.text)

    # Delete the old feedback first: a bulk DELETE does not cascade, and
    # PostgreSQL enforces the foreign key from feedback to answers.
    old_answer_ids = select(Answer.id).where(Answer.question_id == question.id)
    db.execute(delete(Feedback).where(Feedback.answer_id.in_(old_answer_ids)))
    db.execute(delete(Answer).where(Answer.question_id == question.id))
    answer = Answer(question_id=question.id, text=body.text)
    answer.feedback = Feedback(
        relevance=result["relevance"],
        structure=result["structure"],
        clarity=result["clarity"],
        comments=json.dumps(
            {
                "summary": result["summary"],
                "strengths": result["strengths"],
                "improvements": result["improvements"],
            }
        ),
    )
    db.add(answer)
    db.flush()

    # Update interview progress and overall score (0-100)
    answers = _interview_answers(db, interview.id)
    total_questions = len(interview.questions)
    scores = [
        (a.feedback.relevance + a.feedback.structure + a.feedback.clarity) / 3
        for a in answers
        if a.feedback
    ]
    interview.score = round(sum(scores) / len(scores) * 10) if scores else None
    interview.status = "completed" if len(answers) >= total_questions else "in_progress"

    db.commit()
    db.refresh(answer)
    return success("Answer evaluated successfully.", _answer_dict(answer))


@router.get("/answers")
def list_answers(
    interview_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = _get_accessible(db, interview_id, user)
    answers = _interview_answers(db, interview.id)
    return success("Answers retrieved successfully.", [_answer_dict(a) for a in answers])