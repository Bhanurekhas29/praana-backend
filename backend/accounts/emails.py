from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def reset_link(user):
    """Link in the email. It opens a small web page that opens the app or lets the member set a new password."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return f"{settings.SITE_URL.rstrip('/')}/reset-password/?uid={uid}&token={token}"


def send_password_reset_email(user):
    link = reset_link(user)
    hours = settings.PASSWORD_RESET_TIMEOUT // 3600
    text = (
        f"Hi {user.name},\n\n"
        "We received a request to reset your Praana password.\n"
        f"Open this link to choose a new password (it works for {hours} hours):\n\n{link}\n\n"
        "If you did not ask for this, you can ignore this email. Your password will not change.\n\n"
        "Breathe. Move. Be well.\nThe Praana team\n"
    )
    html = (
        f"<div style='font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#1F3A3D'>"
        f"<h2 style='color:#2F5D55'>Reset your Praana password</h2>"
        f"<p>Hi {user.name},</p>"
        f"<p>We received a request to reset your password. The link works for {hours} hours.</p>"
        f"<p><a href='{link}' style='display:inline-block;background:#5B8C7A;color:#fff;padding:12px 24px;"
        f"border-radius:999px;text-decoration:none;font-weight:bold'>Choose a new password</a></p>"
        f"<p style='font-size:13px;color:#667'>If you did not ask for this, you can ignore this email. "
        f"Your password will not change.</p></div>"
    )
    message = EmailMultiAlternatives("Reset your Praana password", text, settings.DEFAULT_FROM_EMAIL, [user.email])
    message.attach_alternative(html, "text/html")
    message.send()
