"""Tests for the HR job-positions API (FR-13). The backend must be running."""
import json
import urllib.error
import urllib.request
import uuid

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
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def check(name, expected, actual):
    ok = expected == actual
    results.append(ok)
    print(f"{name:<46} expected {expected} actual {actual}  {'OK' if ok else 'FAIL'}")


def register(role):
    email = f"{role}-{uuid.uuid4().hex[:8]}@example.com"
    status, body = call(
        "POST",
        "/api/v1/auth/register",
        {"name": f"Test {role}", "email": email, "password": "password123", "role": role},
    )
    if status != 201:
        raise SystemExit(f"Could not register a {role} user: {status} {body}")
    return body["data"]["accessToken"]


hr1, hr2, cand = register("hr"), register("hr"), register("candidate")
valid = {"title": "Junior Web Developer", "description": "Build React apps and Python REST APIs."}

status, body = call("POST", "/api/v1/job-positions", valid, hr1)
check("HR creates a position", 201, status)
pid = body["data"]["id"]

check("Invalid body (title too short)", 400, call("POST", "/api/v1/job-positions", {"title": "ab", "description": "short"}, hr1)[0])
check("Candidate creates a position", 403, call("POST", "/api/v1/job-positions", valid, cand)[0])
check("Create without token", 401, call("POST", "/api/v1/job-positions", valid)[0])
check("HR lists own positions", 200, call("GET", "/api/v1/job-positions", token=hr1)[0])
check("Candidate lists positions", 403, call("GET", "/api/v1/job-positions", token=cand)[0])
check("HR gets own position", 200, call("GET", f"/api/v1/job-positions/{pid}", token=hr1)[0])
check("Other HR gets the position", 404, call("GET", f"/api/v1/job-positions/{pid}", token=hr2)[0])

updated = {"title": "Senior Web Developer", "description": "Lead React work and review code."}
check("HR updates own position", 200, call("PUT", f"/api/v1/job-positions/{pid}", updated, hr1)[0])
check("Other HR updates the position", 404, call("PUT", f"/api/v1/job-positions/{pid}", updated, hr2)[0])

status, body = call("POST", f"/api/v1/job-positions/{pid}/questions", {"text": "Tell me about a React project you built."}, hr1)
check("HR adds a question", 201, status)
qid = body["data"]["id"]
check("Invalid question (too short)", 400, call("POST", f"/api/v1/job-positions/{pid}/questions", {"text": "hi"}, hr1)[0])
check("Other HR adds a question", 404, call("POST", f"/api/v1/job-positions/{pid}/questions", {"text": "Not allowed to add this."}, hr2)[0])

status, body = call("GET", f"/api/v1/job-positions/{pid}", token=hr1)
check("Position now has 1 question", 1, len(body["data"]["questions"]))

check("Other HR deletes the question", 404, call("DELETE", f"/api/v1/job-positions/{pid}/questions/{qid}", token=hr2)[0])
check("HR deletes the question", 200, call("DELETE", f"/api/v1/job-positions/{pid}/questions/{qid}", token=hr1)[0])
check("Delete the same question again", 404, call("DELETE", f"/api/v1/job-positions/{pid}/questions/{qid}", token=hr1)[0])
check("Other HR deletes the position", 404, call("DELETE", f"/api/v1/job-positions/{pid}", token=hr2)[0])
check("HR deletes own position", 200, call("DELETE", f"/api/v1/job-positions/{pid}", token=hr1)[0])
check("Get the deleted position", 404, call("GET", f"/api/v1/job-positions/{pid}", token=hr1)[0])

print(f"\n{sum(results)} of {len(results)} checks passed")