"""Tests for sharing (FR-14) and HR evaluation (FR-15).
The backend must be running with AI_MOCK=true; run from the project root."""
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
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def check(name, expected, actual):
    ok = expected == actual
    results.append(ok)
    print(f"{name:<50} expected {expected} actual {actual}  {'OK' if ok else 'FAIL'}")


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


hr1, hr2 = make_user("hr"), make_user("hr")
cand1, cand2 = make_user("candidate"), make_user("candidate")

# setup: an HR position with 2 questions, an interview started from it, one answer
status, body = call(
    "POST", "/api/v1/job-positions",
    {"title": "Review Test Developer", "description": "Build and test web applications."}, hr1,
)
if status != 201:
    raise SystemExit(f"Could not create a position: {status} {body}")
pid = body["data"]["id"]
for t in ["Tell me about a project you are proud of.", "How do you debug a failing API request?"]:
    call("POST", f"/api/v1/job-positions/{pid}/questions", {"text": t}, hr1)

status, body = call("POST", f"/api/v1/open-positions/{pid}/interviews", {"mode": "text"}, cand1)
if status != 201:
    raise SystemExit(f"Could not start an interview: {status} {body}")
iid = body["data"]["id"]
status, body = call("GET", f"/api/v1/interviews/{iid}/questions", token=cand1)
qids = [q["id"] for q in body["data"]]
status, body = call(
    "POST", f"/api/v1/interviews/{iid}/questions/{qids[0]}/answer",
    {"text": "I built a REST API with FastAPI and tested every endpoint with curl."}, cand1,
)
check("Candidate answers question 1 (mock AI)", 201, status)

# before sharing
status, body = call("GET", f"/api/v1/interviews/{iid}", token=cand1)
check("Interview is not shared yet", False, body["data"]["sharedWithHr"])
check("HR sees nothing before sharing", 404, call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)[0])

# sharing rules
status, body = call(
    "POST", "/api/v1/interviews",
    {"jobTitle": "Plain Interview", "jobDescription": "Created without an HR position.", "mode": "text"}, cand1,
)
plain_id = body["data"]["id"]
check("Share an interview without a position", 409, call("PUT", f"/api/v1/interviews/{plain_id}/share", token=cand1)[0])
check("Other candidate shares it", 404, call("PUT", f"/api/v1/interviews/{iid}/share", token=cand2)[0])
check("HR user tries to share it", 404, call("PUT", f"/api/v1/interviews/{iid}/share", token=hr1)[0])
check("Share without token", 401, call("PUT", f"/api/v1/interviews/{iid}/share")[0])

status, body = call("PUT", f"/api/v1/interviews/{iid}/share", token=cand1)
check("Candidate shares with HR", 200, status)
check("Interview shows sharedWithHr", True, body["data"]["sharedWithHr"])
check("Sharing again is safe", 200, call("PUT", f"/api/v1/interviews/{iid}/share", token=cand1)[0])

# HR side
status, body = call("GET", "/api/v1/hr/candidates", token=hr1)
check("HR lists shared interviews", 200, status)
mine = [c for c in body["data"] if c["interviewId"] == iid]
check("The shared interview is in the list", 1, len(mine))
check("It is not evaluated yet", False, mine[0]["evaluated"] if mine else None)
status, body = call("GET", "/api/v1/hr/candidates", token=hr2)
check("Other HR does not see it", 0, len([c for c in body["data"] if c["interviewId"] == iid]))
check("Candidate opens the HR list", 403, call("GET", "/api/v1/hr/candidates", token=cand1)[0])
check("HR list without token", 401, call("GET", "/api/v1/hr/candidates")[0])

status, body = call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)
check("HR opens the shared interview", 200, status)
data = body.get("data", {})
check("It has 2 questions", 2, len(data.get("questions", [])))
check("Question 1 has an answer with feedback", True, bool(data["questions"][0]["answer"] and data["questions"][0]["answer"]["feedback"]))
check("Question 2 has no answer yet", None, data["questions"][1]["answer"])
check("Candidate id is not exposed", True, "ownerId" not in data.get("interview", {}))
check("No evaluation yet", None, data.get("evaluation"))
check("Other HR opens it", 404, call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr2)[0])
check("Candidate opens the HR view", 403, call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=cand1)[0])

# evaluation (FR-15)
good = {"relevance": 4, "structure": 3, "clarity": 5, "communication": 4, "comment": "Clear answers."}
check("Score out of range (6)", 400, call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", {**good, "relevance": 6}, hr1)[0])
check("Score out of range (0)", 400, call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", {**good, "clarity": 0}, hr1)[0])
check("Missing field", 400, call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", {"relevance": 4}, hr1)[0])
check("Other HR evaluates", 404, call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", good, hr2)[0])
check("Candidate evaluates", 403, call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", good, cand1)[0])
status, body = call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", good, hr1)
check("HR saves the evaluation", 200, status)
check("Average is 4.0", 4.0, body["data"]["average"])
status, body = call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)
check("Detail shows the saved evaluation", 4, body["data"]["evaluation"]["relevance"])
status, body = call("PUT", f"/api/v1/hr/shared-interviews/{iid}/evaluation", {**good, "comment": "Updated comment."}, hr1)
check("HR updates the evaluation", 200, status)
status, body = call("GET", "/api/v1/hr/candidates", token=hr1)
check("List now shows it as evaluated", True, [c for c in body["data"] if c["interviewId"] == iid][0]["evaluated"])

# revoking and cascade
check("Other candidate stops sharing", 404, call("DELETE", f"/api/v1/interviews/{iid}/share", token=cand2)[0])
status, body = call("DELETE", f"/api/v1/interviews/{iid}/share", token=cand1)
check("Candidate stops sharing", 200, status)
check("sharedWithHr is false again", False, body["data"]["sharedWithHr"])
check("HR loses access", 404, call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)[0])
check("Stopping twice", 404, call("DELETE", f"/api/v1/interviews/{iid}/share", token=cand1)[0])
call("PUT", f"/api/v1/interviews/{iid}/share", token=cand1)
status, body = call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)
check("Earlier evaluation is kept after resharing", 4, (body.get("data", {}).get("evaluation") or {}).get("relevance"))
check("Candidate deletes the shared, evaluated interview", 200, call("DELETE", f"/api/v1/interviews/{iid}", token=cand1)[0])
check("HR no longer finds it", 404, call("GET", f"/api/v1/hr/shared-interviews/{iid}", token=hr1)[0])

print(f"\n{sum(results)} of {len(results)} checks passed")