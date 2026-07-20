import smtplib
import traceback
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.utils.config import settings


def send_reset_email(to_email: str, reset_link: str):
    """Send password reset email via Gmail SMTP."""

    if not settings.EMAIL_USER or not settings.EMAIL_APP_PASSWORD:
        raise RuntimeError(
            "EMAIL_USER or EMAIL_APP_PASSWORD is not configured."
        )

    email_user = settings.EMAIL_USER.strip()
    app_password = settings.EMAIL_APP_PASSWORD.strip().replace(" ", "")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Reset your InsightAI Password"
    msg["From"] = email_user
    msg["To"] = to_email

    text = f"""
Hi,

We received a request to reset your InsightAI password.

Reset Link:
{reset_link}

This link expires in 30 minutes.

If you didn't request this, please ignore this email.

Thanks,
InsightAI Team
"""

    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif;">
        <h2>Reset your InsightAI Password</h2>

        <p>We received a request to reset your password.</p>

        <p>
            <a href="{reset_link}"
               style="background:#0D9488;
                      color:white;
                      padding:12px 20px;
                      text-decoration:none;
                      border-radius:6px;">
                Reset Password
            </a>
        </p>

        <p>This link expires in <b>30 minutes</b>.</p>

        <p>If you didn't request this, simply ignore this email.</p>

        <br>

        <p>Thanks,<br>InsightAI Team</p>
      </body>
    </html>
    """

    msg.attach(MIMEText(text, "plain"))
    msg.attach(MIMEText(html, "html"))

    try:
        print("Connecting to Gmail SMTP...")

        server = smtplib.SMTP(
            settings.EMAIL_HOST,
            settings.EMAIL_PORT,
            timeout=30
        )

        server.ehlo()

        print("Starting TLS...")
        server.starttls()

        server.ehlo()

        print("Logging in...")
        server.login(email_user, app_password)

        print("Sending email...")
        server.sendmail(
            email_user,
            to_email,
            msg.as_string()
        )

        print(f"Email sent successfully to {to_email}")

        server.quit()

    except Exception:
        print("========== EMAIL ERROR ==========")
        traceback.print_exc()
        print("================================")
        raise