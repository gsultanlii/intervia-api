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



MOCK_FEEDBACK_NOTE = "This is mock feedback for development."


def evaluate_answer(job_title: str, question: str, answer: str) -> dict:
    """Returns {relevance, structure, clarity (0-10), summary, strengths, improvements}."""
    if _mock_enabled():
        words = len(answer.split())
        base = 4 if words < 30 else 6 if words < 80 else 8
        return {
            "relevance": min(10, base + 1),
            "structure": base,
            "clarity": min(10, base + 1),
            "summary": f"Your answer has {words} words. {MOCK_FEEDBACK_NOTE}",
            "strengths": ["You addressed the question directly."],
            "improvements": [
                "Add a concrete example with measurable results.",
                "Use a clear structure: situation, action, result.",
            ],
        }

    system = (
        "You are an experienced interviewer evaluating a candidate's answer. "
        "Score relevance, structure and clarity as integers from 0 to 10. "
        "Return ONLY a JSON object: "
        '{"relevance": 0, "structure": 0, "clarity": 0, "summary": "...", '
        '"strengths": ["..."], "improvements": ["..."]}'
    )
    user = f"Job title: {job_title}\n\nQuestion: {question}\n\nCandidate answer:\n{answer[:5000]}"
    try:
        resp = _get_client().chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            max_tokens=600,
            temperature=0.3,
        )
        data = json.loads(resp.choices[0].message.content)

        def score(key):
            return max(0, min(10, int(data[key])))

        return {
            "relevance": score("relevance"),
            "structure": score("structure"),
            "clarity": score("clarity"),
            "summary": str(data.get("summary", "")),
            "strengths": [str(s) for s in data.get("strengths", [])][:5],
            "improvements": [str(s) for s in data.get("improvements", [])][:5],
        }
    except ApiError:
        raise
    except Exception as exc:
        print(f"[AI ERROR] {type(exc).__name__}: {exc}")
        raise ApiError(502, "AI_FAILED", "The AI service failed to evaluate the answer.")