"""Tests for the HR position -> candidate link. Backend must be running; run from the project root."""
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

from app.database import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402

BASE = "http://127.0.0.1:8000"
results = []


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}"), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), {k.lower(): v for k, v in e.headers.items()}


def check(name, expected, actual):
    ok = expected == actual
    results.append(ok)
    print(f"{name:<48} expected {expected} actual {actual}  {'OK' if ok else 'FAIL'}")


def make_user(role):
    with SessionLocal() as db:
        user = User(
            name=f"Test {role}",
            email=f"{role}-{uuid.uuid4().hex[:8]}@example.com",
            password_hash=hash_password("password123"),
            role=role,
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return create_access_token(user.id)


hr, cand1, cand2 = make_user("hr"), make_user("candidate"), make_user("candidate")

status, body, _ = call(
    "POST", "/api/v1/job-positions",
    {"title": "Link Test Developer", "description": "Build and test web applications."}, hr,
)
if status != 201:
    raise SystemExit(f"Could not create a position: {status} {body}")
pid = body["data"]["id"]
q_texts = ["Tell me about a project you are proud of.", "How do you debug a failing API request?"]
for t in q_texts:
    call("POST", f"/api/v1/job-positions/{pid}/questions", {"text": t}, hr)

status, body, _ = call("GET", "/api/v1/open-positions", token=cand1)
check("Candidate lists open positions", 200, status)
mine = [p for p in body.get("data", []) if p["id"] == pid]
check("The new position is in the list", 1, len(mine))
check("Position shows 2 questions", 2, mine[0]["questionCount"] if mine else None)
check("List does not expose ownerId", True, bool(mine) and "ownerId" not in mine[0])
check("List without token", 401, call("GET", "/api/v1/open-positions")[0])

status, body, headers = call("POST", f"/api/v1/open-positions/{pid}/interviews", {"mode": "voice"}, cand1)
check("Candidate starts an interview", 201, status)
if status != 201:
    raise SystemExit(f"Could not start an interview: {status} {body}")
iid = body["data"]["id"]
check("Interview has the position's title", "Link Test Developer", body["data"]["jobTitle"])
check("Interview stores the position id", pid, body["data"]["jobPositionId"])
check("Location header is set", f"/api/v1/interviews/{iid}", headers.get("location"))

status, body, _ = call("GET", f"/api/v1/interviews/{iid}/questions", token=cand1)
check("Candidate reads the questions", 200, status)
check("Questions are the HR questions, in order", q_texts, [q["text"] for q in body.get("data", [])])

check("Invalid mode", 400, call("POST", f"/api/v1/open-positions/{pid}/interviews", {"mode": "video"}, cand1)[0])
check("Unknown position", 404, call("POST", "/api/v1/open-positions/job_nope/interviews", {"mode": "text"}, cand1)[0])
check("Start without token", 401, call("POST", f"/api/v1/open-positions/{pid}/interviews", {"mode": "text"})[0])
check(
    "AI generation is blocked for this interview", 409,
    call("POST", f"/api/v1/interviews/{iid}/questions/generate", {"cvId": "cv_none", "count": 5}, cand1)[0],
)
check("Other candidate reads the interview", 404, call("GET", f"/api/v1/interviews/{iid}", token=cand2)[0])
check("Other candidate reads its questions", 404, call("GET", f"/api/v1/interviews/{iid}/questions", token=cand2)[0])

check("HR deletes the position", 200, call("DELETE", f"/api/v1/job-positions/{pid}", token=hr)[0])
check("Interview survives the deletion", 200, call("GET", f"/api/v1/interviews/{iid}", token=cand1)[0])
status, body, _ = call("GET", f"/api/v1/interviews/{iid}/questions", token=cand1)
check("Its questions survive the deletion", 2, len(body.get("data", [])))

print(f"\n{sum(results)} of {len(results)} checks passed")