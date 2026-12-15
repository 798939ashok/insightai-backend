from app.utils.config import settings


def send_reset_email(to_email: str, reset_link: str):
    """Sends a password reset email via the Resend HTTPS API.

    We switched away from Gmail SMTP because Render's free tier blocks
    outbound SMTP ports (25/465/587) at the network level, which caused
    connections to Gmail to hang and eventually time out. Resend's API
    works over plain HTTPS (port 443), which is never blocked.

    Raises if RESEND_API_KEY isn't configured or if sending fails, so the
    caller can decide how to handle that (e.g. log it without leaking to
    the user whether the account exists).
    """
    if not settings.RESEND_API_KEY:
        raise RuntimeError("Email is not configured (RESEND_API_KEY missing in .env)")

    try:
        import resend
    except ModuleNotFoundError as e:
        raise RuntimeError("Missing dependency 'resend'. Install with: pip install resend") from e

    resend.api_key = settings.RESEND_API_KEY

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

    resend.Emails.send({
        "from": settings.RESEND_FROM_EMAIL,
        "to": [to_email],
        "subject": "Reset your InsightAI password",
        "text": text_body,
        "html": html_body,
    })