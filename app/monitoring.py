import threading
import time
from collections import deque

from sqlalchemy import text

from app.alerts import send_alert
from app.database import SessionLocal

_lock = threading.Lock()
_requests: deque = deque()  # (timestamp, duration)
_ai: deque = deque()  # (timestamp, failed)
_cv: deque = deque()  # (timestamp, failed)
_stt: deque = deque()  # (timestamp, failed)

def _trim(d: deque, now: float, window: int) -> None:
    while d and d[0][0] < now - window:
        d.popleft()


def _is_ai_call(method: str, path: str) -> bool:
    return method == "POST" and (path.endswith("/questions/generate") or path.endswith("/answer"))


def record(method: str, path: str, status: int, duration: float) -> None:
    now = time.time()
    with _lock:
        if status >= 500:
            send_alert("server_error", f"[ALERT] Intervia server error {status} on {method} {path}.")

        _requests.append((now, duration))
        _trim(_requests, now, 300)
        if len(_requests) >= 10:
            avg = sum(d for _, d in _requests) / len(_requests)
            if avg > 5:
                send_alert("slow", f"[WARNING] Intervia API is responding slowly (avg {avg:.1f}s).")

        if _is_ai_call(method, path):
            _ai.append((now, status >= 500))
            _trim(_ai, now, 300)
            failed = sum(1 for _, f in _ai if f)
            if len(_ai) >= 3 and failed / len(_ai) > 0.10:
                rate = round(failed / len(_ai) * 100)
                send_alert("ai", f"[ALERT] AI service is experiencing failures ({rate}% error rate).")

        if method == "POST" and path == "/api/v1/cvs":
            _cv.append((now, status >= 400))
            _trim(_cv, now, 600)
            if sum(1 for _, f in _cv if f) > 5:
                send_alert("cv", "[WARNING] Multiple CV upload failures detected. Please check the upload service.")

        if method == "POST" and path == "/api/v1/transcribe":
            _stt.append((now, status >= 500))
            _trim(_stt, now, 300)
            if sum(1 for _, f in _stt if f) > 3:
                send_alert("stt", "[WARNING] Whisper speech recognition service is experiencing errors.")



def _db_watchdog() -> None:
    failures = 0
    while True:
        time.sleep(60)
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
            failures = 0
        except Exception:
            failures += 1
            if failures >= 3:
                send_alert("db", "[ALERT] Database connection failed. Please check PostgreSQL.")


def start_watchdog() -> None:
    threading.Thread(target=_db_watchdog, daemon=True).start()