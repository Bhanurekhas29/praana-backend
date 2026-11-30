"""6-digit email codes: make, send, check. Codes last 10 minutes, allow 5 wrong tries, and can be re-sent once a minute."""
import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

from .models import EmailCode

CODE_MINUTES = 10
MAX_TRIES = 5
RESEND_SECONDS = 60
MAX_PER_HOUR = 6


class TooSoon(Exception):
    def __init__(self, wait):
        self.wait = wait


def _hash(code):
    return hmac.new(settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()


def send_code(user, skip_wait=False):
    """Make a fresh code for the member's current email and mail it. Raises TooSoon if asked too often.
    skip_wait is for a changed email address, which should get its code at once."""
    now = timezone.now()
    recent = user.email_codes.filter(created_at__gt=now - timedelta(hours=1))
    last = recent.first()
    if last and not skip_wait and (now - last.created_at).total_seconds() < RESEND_SECONDS:
        raise TooSoon(int(RESEND_SECONDS - (now - last.created_at).total_seconds()) + 1)
    if recent.count() >= MAX_PER_HOUR:
        raise TooSoon(3600)
    code = f"{secrets.randbelow(1_000_000):06d}"
    entry = EmailCode.objects.create(user=user, email=user.email, code_hash=_hash(code))
    try:
        _mail(user, code)
    except Exception:
        entry.delete()  # a code nobody received should not use up the member's tries
        raise
    user.email_codes.filter(used=False).exclude(pk=entry.pk).update(used=True)  # older codes stop working


def check_code(user, code):
    """True, and the email is marked verified, if the code is right. False otherwise."""
    code = (code or "").strip()
    entry = user.email_codes.filter(used=False, email=user.email).first()
    if entry is None or entry.created_at < timezone.now() - timedelta(minutes=CODE_MINUTES) or entry.attempts >= MAX_TRIES:
        return False
    entry.attempts += 1
    if not hmac.compare_digest(entry.code_hash, _hash(code)):
        entry.save(update_fields=["attempts"])
        return False
    entry.used = True
    entry.save(update_fields=["used", "attempts"])
    user.email_verified = True
    user.save(update_fields=["email_verified"])
    return True


def _mail(user, code):
    text = (
        f"Hi {user.name},\n\nYour Praana verification code is:\n\n    {code}\n\n"
        f"It works for {CODE_MINUTES} minutes. If you did not sign up for Praana, you can ignore this email.\n\n"
        "Breathe. Move. Be well.\nThe Praana team\n"
    )
    html = (
        "<div style='font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#1F3A3D'>"
        "<h2 style='color:#2F5D55'>Verify your email</h2>"
        f"<p>Hi {user.name}, enter this code in the Praana app:</p>"
        f"<p style='font-size:34px;letter-spacing:8px;font-weight:bold;color:#2F5D55;margin:18px 0'>{code}</p>"
        f"<p style='font-size:13px;color:#667'>It works for {CODE_MINUTES} minutes. "
        "If you did not sign up for Praana, you can ignore this email.</p></div>"
    )
    message = EmailMultiAlternatives(f"{code} is your Praana verification code", text, settings.DEFAULT_FROM_EMAIL, [user.email])
    message.attach_alternative(html, "text/html")
    message.send()
