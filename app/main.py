import logging
import os
import time

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.alerts import send_alert
from app.answers import router as answers_router
from app.auth import get_current_user
from app.auth_routes import router as auth_router
from app.cv import router as cv_router
from app.database import Base, SessionLocal, engine
from app.greeting import router as greeting_router
from app.hr_review import router as hr_review_router
from app.interviews import router as interviews_router
from app.job_positions import router as job_positions_router
from app.models import User
from app.monitoring import record, start_watchdog
from app.open_positions import router as open_positions_router
from app.questions import router as questions_router
from app.responses import register_error_handlers, success
from app.seed import seed
from app.sharing import router as sharing_router
from app.transcribe import router as transcribe_router

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("logs/app.log", encoding="utf-8")],
)
logger = logging.getLogger("intervia")

Base.metadata.create_all(engine)
with SessionLocal() as _db:
    seed(_db)

app = FastAPI(title="Intervia API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)


@app.middleware("http")
async def monitor(request: Request, call_next):
    start = time.time()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        send_alert("exception", f"[ALERT] Unhandled error on {request.method} {request.url.path}.")
        raise
    if request.url.path != "/health":
        record(request.method, request.url.path, response.status_code, time.time() - start)
    return response


app.include_router(greeting_router)
app.include_router(interviews_router)
app.include_router(auth_router)
app.include_router(cv_router)
app.include_router(questions_router)
app.include_router(answers_router)
app.include_router(transcribe_router)
app.include_router(job_positions_router)
app.include_router(open_positions_router)
app.include_router(sharing_router)
app.include_router(hr_review_router)
start_watchdog()


@app.get("/health")
def health():
    return success("API is running.", {"status": "ok"})


@app.get("/api/v1/me")
def me(user: User = Depends(get_current_user)):
    return success("Current user retrieved successfully.", user.to_dict())