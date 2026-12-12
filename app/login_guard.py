import threading
import time
from collections import defaultdict, deque

from app.alerts import send_alert

WINDOW_SECONDS = 300  # 5 minutes
MAX_FAILURES = 5

_lock = threading.Lock()
_failures: dict[str, deque] = defaultdict(deque)


def record_failure(email: str) -> None:
    now = time.time()
    with _lock:
        attempts = _failures[email]
        attempts.append(now)
        while attempts and attempts[0] < now - WINDOW_SECONDS:
            attempts.popleft()
        count = len(attempts)

    if count >= MAX_FAILURES:
        # The email is not included in the message to avoid leaking user data.
        send_alert(
            f"login:{email}",
            "[WARNING] Multiple failed login attempts detected for a user account.",
        )


def record_success(email: str) -> None:
    with _lock:
        _failures.pop(email, None)