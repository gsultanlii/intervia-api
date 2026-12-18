import logging
import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger("intervia.email")


def send_verification_email(to_email: str, name: str, code: str) -> bool:
    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")

    if not (host and user and password):
        # Development fallback only: SMTP is not configured
        log.warning("SMTP not configured. Verification code for %s: %s", to_email, code)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Your Intervia verification code"
    msg["From"] = os.getenv("EMAIL_FROM", user)
    msg["To"] = to_email
    msg.set_content(
        f"Hi {name},\n\n"
        f"Your Intervia verification code is: {code}\n"
        "It expires in 15 minutes.\n\n"
        "If you did not create an account, you can ignore this email."
    )
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        log.exception("Failed to send verification email to %s", to_email)
        return False
