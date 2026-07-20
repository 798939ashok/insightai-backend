import socket
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.utils.config import settings

# --- IPv4-only DNS resolution for SMTP -------------------------------------
# Render's free-tier network doesn't route outbound IPv6, but smtp.gmail.com
# resolves to both IPv4 and IPv6 addresses. Python's socket layer tries
# whatever getaddrinfo() returns first, which can be the IPv6 one, causing
# "[Errno 101] Network is unreachable". This forces IPv4 only, for every
# socket connection made by smtplib (and anything else in this process).
_orig_getaddrinfo = socket.getaddrinfo


def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)


socket.getaddrinfo = _ipv4_only_getaddrinfo
# ---------------------------------------------------------------------------


def send_reset_email(to_email: str, reset_link: str):
    """Sends a password reset email via Gmail SMTP. Raises if EMAIL_USER /
    EMAIL_APP_PASSWORD aren't configured or if sending fails, so the caller
    can decide how to handle that (e.g. log it without leaking to the user
    whether the account exists)."""
    if not settings.EMAIL_USER or not settings.EMAIL_APP_PASSWORD:
        raise RuntimeError("Email is not configured (EMAIL_USER / EMAIL_APP_PASSWORD missing in .env)")

    email_user = settings.EMAIL_USER.strip()
    app_password = settings.EMAIL_APP_PASSWORD.replace(" ", "").strip()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Reset your InsightAI password"
    msg["From"] = email_user
    msg["To"] = to_email

    text_body = f"""Hi,

We received a request to reset your InsightAI password.

Reset your password here (this link expires in 30 minutes):
{reset_link}

If you didn't request this, you can safely ignore this email.

— InsightAI
"""

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: 0 auto;">
      <h2 style="color:#0D9488;">Reset your InsightAI password</h2>
      <p>We received a request to reset your password. This link expires in 30 minutes.</p>
      <p style="margin: 24px 0;">
        <a href="{reset_link}" style="background:#0D9488;color:#fff;padding:12px 20px;
           border-radius:8px;text-decoration:none;font-weight:bold;">Reset Password</a>
      </p>
      <p style="color:#64748B;font-size:13px;">If you didn't request this, you can safely ignore this email.</p>
    </div>
    """

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT, timeout=15) as server:
        server.starttls()
        server.login(email_user, app_password)
        server.sendmail(email_user, to_email, msg.as_string())