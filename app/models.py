from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: uuid4().hex)
    name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default="user")
    token: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)  # müvəqqəti, sonra JWT
    email: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_code_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    verification_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    verification_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    verification_attempts: Mapped[int] = mapped_column(Integer, default=0)

    interviews = relationship("Interview", back_populates="owner")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "role": self.role}


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: f"interview_{uuid4().hex[:8]}"
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    job_title: Mapped[str] = mapped_column(String(100))
    job_description: Mapped[str] = mapped_column(Text)
    job_position_id: Mapped[str | None] = mapped_column(
        ForeignKey("job_positions.id", ondelete="SET NULL"), nullable=True
    )
    mode: Mapped[str] = mapped_column(String(10), default="text")
    status: Mapped[str] = mapped_column(String(20), default="ready")
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    owner = relationship("User", back_populates="interviews")
    questions = relationship("Question", back_populates="interview", cascade="all, delete-orphan")
    share = relationship(
        "InterviewShare", back_populates="interview", uselist=False, cascade="all, delete-orphan"
    )
    evaluations = relationship(
        "HrEvaluation", back_populates="interview", cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "ownerId": self.owner_id,
            "jobTitle": self.job_title,
            "jobDescription": self.job_description,
            "jobPositionId": self.job_position_id,
            "sharedWithHr": self.share is not None,
            "mode": self.mode,
            "status": self.status,
            "score": self.score,
            "createdAt": self.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id"))
    text: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=1)

    interview = relationship("Interview", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_path: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    question = relationship("Question", back_populates="answers")
    feedback = relationship("Feedback", back_populates="answer", uselist=False, cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    answer_id: Mapped[int] = mapped_column(ForeignKey("answers.id"), unique=True)
    relevance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    structure: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    answer = relationship("Answer", back_populates="feedback")


class CV(Base):
    __tablename__ = "cvs"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: f"cv_{uuid4().hex[:8]}"
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    filename: Mapped[str] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    def to_dict(self, include_text: bool = False):
        data = {
            "id": self.id,
            "ownerId": self.owner_id,
            "filename": self.filename,
            "textLength": len(self.text),
            "preview": self.text[:200],
            "createdAt": self.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if include_text:
            data["text"] = self.text
        return data


class JobPosition(Base):
    __tablename__ = "job_positions"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: f"job_{uuid4().hex[:8]}"
    )
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    questions = relationship(
        "PositionQuestion",
        back_populates="job_position",
        cascade="all, delete-orphan",
        order_by="PositionQuestion.sort_order",
    )

    def to_dict(self, include_questions: bool = False):
        data = {
            "id": self.id,
            "ownerId": self.owner_id,
            "title": self.title,
            "description": self.description,
            "questionCount": len(self.questions),
            "createdAt": self.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if include_questions:
            data["questions"] = [q.to_dict() for q in self.questions]
        return data


class PositionQuestion(Base):
    __tablename__ = "position_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_position_id: Mapped[str] = mapped_column(ForeignKey("job_positions.id"))
    text: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=1)

    job_position = relationship("JobPosition", back_populates="questions")

    def to_dict(self):
        return {"id": self.id, "text": self.text, "order": self.sort_order}


class InterviewShare(Base):
    """A candidate's consent: this interview is visible to one HR user (FR-14)."""

    __tablename__ = "interview_shares"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id"), unique=True)
    hr_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    interview = relationship("Interview", back_populates="share")


class HrEvaluation(Base):
    """An HR user's rubric scores (1-5) for a shared interview (FR-15)."""

    __tablename__ = "hr_evaluations"
    __table_args__ = (UniqueConstraint("interview_id", "hr_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id"))
    hr_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    relevance: Mapped[int] = mapped_column(Integer)
    structure: Mapped[int] = mapped_column(Integer)
    clarity: Mapped[int] = mapped_column(Integer)
    communication: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    interview = relationship("Interview", back_populates="evaluations")

    def to_dict(self):
        scores = [self.relevance, self.structure, self.clarity, self.communication]
        return {
            "relevance": self.relevance,
            "structure": self.structure,
            "clarity": self.clarity,
            "communication": self.communication,
            "average": round(sum(scores) / len(scores), 1),
            "comment": self.comment or "",
            "updatedAt": self.updated_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }