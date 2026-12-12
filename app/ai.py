import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from app.responses import ApiError

load_dotenv()

_client = None

MOCK_QUESTIONS = [
    "Tell me about yourself and why you are applying for this position.",
    "Describe a project from your CV that you are most proud of. What was your role?",
    "Which technical skills from your CV are most relevant to this job, and how have you used them?",
    "Tell me about a time you faced a difficult problem. How did you solve it?",
    "How do you handle tight deadlines or working in a team with conflicting opinions?",
    "Where do you see yourself in two years, and how does this role fit that plan?",
    "Do you have any questions for us about the role or the team?",
    "What is your biggest weakness, and what are you doing to improve it?",
    "Describe a time you had to learn a new technology quickly.",
    "Why should we hire you over other candidates?",
]


def _mock_enabled() -> bool:
    return os.getenv("AI_MOCK", "").lower() in ("1", "true", "yes")


def _get_client() -> OpenAI:
    global _client
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise ApiError(503, "AI_NOT_CONFIGURED", "OpenAI API key is not configured.")
    if _client is None:
        _client = OpenAI(api_key=key, timeout=30)
    return _client


def generate_questions(job_title: str, job_description: str, cv_text: str, count: int) -> list[str]:
    if _mock_enabled():
        return MOCK_QUESTIONS[:count]

    system = (
        "You are an experienced interviewer. Write realistic interview questions "
        "tailored to the candidate's CV and the target job. Mix technical, behavioral "
        "and situational questions. Return ONLY a JSON object: "
        '{"questions": ["...", "..."]}'
    )
    user = (
        f"Job title: {job_title}\n\nJob description:\n{job_description[:4000]}\n\n"
        f"Candidate CV:\n{cv_text[:6000]}\n\nWrite {count} questions."
    )
    try:
        resp = _get_client().chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            max_tokens=800,
            temperature=0.7,
        )
        data = json.loads(resp.choices[0].message.content)
        questions = [q.strip() for q in data["questions"] if isinstance(q, str) and q.strip()]
    except ApiError:
        raise
    except Exception as exc:
        print(f"[AI ERROR] {type(exc).__name__}: {exc}")
        raise ApiError(502, "AI_FAILED", "The AI service failed to generate questions.")
    if not questions:
        raise ApiError(502, "AI_FAILED", "The AI service returned no questions.")
    return questions[:count]
