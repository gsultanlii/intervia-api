"""Speech-to-text (FR-07): turns a recorded spoken answer into text.

The frontend records audio with MediaRecorder, uploads it here, receives the
transcript, shows it in the answer box and submits it through the normal
text-answer endpoint. The audio itself is NOT stored (server disks are
temporary and the transcript is all the feedback needs).

AI_MOCK=true  -> returns a fixed demo transcript (no OpenAI cost)
AI_MOCK off   -> OpenAI transcription (model from OPENAI_TRANSCRIBE_MODEL)
"""
import logging
import os

from fastapi import APIRouter, Depends, File, UploadFile

from app.auth import get_current_user
from app.models import User
from app.responses import ApiError, success

router = APIRouter(prefix="/api/v1", tags=["transcription"])
logger = logging.getLogger("intervia")

MAX_BYTES = 10 * 1024 * 1024  # 10 MB (OpenAI accepts up to 25 MB)
MIN_BYTES = 1024  # anything smaller is effectively empty
MAX_TEXT_CHARS = 5000

# content type -> file extension (OpenAI needs an extension-bearing filename)
EXTENSIONS = {
    "audio/webm": "webm",
    "video/webm": "webm",
    "audio/mp4": "mp4",
    "audio/x-m4a": "m4a",
    "audio/m4a": "m4a",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/ogg": "ogg",
}

MOCK_TRANSCRIPT = (
    "This is a demo transcript of my spoken answer. First, I describe the "
    "situation, then the action I took, and as a result the project was "
    "delivered on time."
)


def _mock_enabled() -> bool:
    return os.getenv("AI_MOCK", "").lower() in ("1", "true", "yes")


def _transcribe_real(data: bytes, ext: str, content_type: str) -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise ApiError(503, "AI_NOT_CONFIGURED", "OpenAI API key is not configured.")
    try:
        from openai import OpenAI

        client = OpenAI(api_key=key, timeout=60)
        result = client.audio.transcriptions.create(
            model=os.getenv("OPENAI_TRANSCRIBE_MODEL", "whisper-1"),
            file=(f"answer.{ext}", data, content_type),
        )
        text = (result.text or "").strip()
    except Exception as exc:
        logger.warning("Transcription failed: %s", type(exc).__name__)
        raise ApiError(502, "TRANSCRIPTION_FAILED", "The speech recognition service failed.")
    if not text:
        raise ApiError(
            422,
            "NO_SPEECH_DETECTED",
            "No speech was detected. Please try again and speak closer to the microphone.",
        )
    return text[:MAX_TEXT_CHARS]


@router.post("/transcribe")
def transcribe(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Transcribe a recorded answer. multipart/form-data, field name: file."""
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    ext = EXTENSIONS.get(content_type)
    if ext is None:
        raise ApiError(
            415, "UNSUPPORTED_AUDIO", "Unsupported audio format. Use webm, mp4, m4a, mp3, wav or ogg."
        )

    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ApiError(413, "AUDIO_TOO_LARGE", "The recording must be 10 MB or smaller.")
    if len(data) < MIN_BYTES:
        raise ApiError(422, "AUDIO_TOO_SHORT", "The recording is empty or too short.")

    text = MOCK_TRANSCRIPT if _mock_enabled() else _transcribe_real(data, ext, content_type)
    return success(
        "Audio transcribed successfully.",
        {"text": text, "wordCount": len(text.split())},
    )
