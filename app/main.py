from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.answers import router as answers_router
from app.auth import get_current_user
from app.auth_routes import router as auth_router
from app.cv import router as cv_router
from app.database import Base, SessionLocal, engine
from app.greeting import router as greeting_router
from app.interviews import router as interviews_router
from app.models import User
from app.questions import router as questions_router
from app.responses import register_error_handlers, success
from app.seed import seed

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
app.include_router(greeting_router)
app.include_router(interviews_router)
app.include_router(auth_router)
app.include_router(cv_router)
app.include_router(questions_router)
app.include_router(answers_router)


@app.get("/health")
def health():
    return success("API is running.", {"status": "ok"})


@app.get("/api/v1/me")
def me(user: User = Depends(get_current_user)):
    return success("Current user retrieved successfully.", user.to_dict())