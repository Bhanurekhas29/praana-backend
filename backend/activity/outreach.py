"""
"We miss you" emails to members who have gone quiet. Inactive = no present day for N days
(the day they signed up counts if they never showed up again). Staff accounts are never contacted.
"""
import logging
from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
import smtplib
import ssl

from django.core.mail import EmailMessage, get_connection
from django.db.models import Max, Q
from django.utils import timezone

from plans.models import Subscription

from .models import EmailSettings, OutreachLog

User = get_user_model()
log = logging.getLogger(__name__)

DAY_CHOICES = [3, 7, 14, 30]
PLAN_CHOICES = [("all", "All members"), ("pro", "Pro members"), ("free", "Free members")]
MAX_PER_SEND = 200  # one batch stays quick; send again for the rest (members already mailed show in the log)


def inactive_members(plan="all", days=7, today=None):
    """Active, non-staff members whose last present day was `days` or more days ago."""
    today = today or timezone.localdate()
    cutoff = today - timedelta(days=days)
    start_after = timezone.make_aware(datetime.combine(cutoff + timedelta(days=1), time.min))
    members = (User.objects.filter(is_active=True, is_staff=False)
               .annotate(last_present=Max("attendance__day", filter=Q(attendance__status="present"))))
    members = members.filter(Q(last_present__lte=cutoff) | Q(last_present__isnull=True, date_joined__lt=start_after))
    pro_ids = Subscription.objects.filter(current_period_end__gt=timezone.now()).values("user_id")
    if plan == "pro":
        members = members.filter(pk__in=pro_ids)
    elif plan == "free":
        members = members.exclude(pk__in=pro_ids)
    return members.order_by("name", "email")


def sendable(members):
    """Only verified addresses (an unverified one may be mistyped or belong to someone else),
    and never members who clicked "unsubscribe"."""
    return members.filter(email_verified=True).exclude(settings__promo_emails=False)


def free_members():
    """Everyone the recurring upgrade email is for: free (not Pro), active, not staff."""
    pro_ids = Subscription.objects.filter(current_period_end__gt=timezone.now()).values("user_id")
    return sendable(User.objects.filter(is_active=True, is_staff=False).exclude(pk__in=pro_ids)).order_by("pk")


UNSUB_SALT = "praana-unsubscribe"


def unsubscribe_url(user):
    return f"{settings.SITE_URL.rstrip('/')}/email/unsubscribe/{signing.dumps(user.pk, salt=UNSUB_SALT)}/"


def user_from_unsubscribe_token(token):
    try:
        return User.objects.filter(pk=signing.loads(token, salt=UNSUB_SALT)).first()
    except signing.BadSignature:
        return None


def personalise(text, user):
    first = (user.name or "").split(" ")[0] or "there"
    return text.replace("{name}", first)


def send_outreach(members, subject, message, sent_by, audience, limit=MAX_PER_SEND, footer=None):
    """One email per member (never a shared To line), each with a link to unsubscribe. Returns the saved OutreachLog.

    footer(user) -> str replaces the standard unsubscribe footer (for emails with their own switch, like class links).
    """
    people = list(members if limit is None else members[:limit])
    sent = failed = 0
    connection = get_connection()  # one connection for the whole batch (one SMTP login, not one per email)
    try:
        connection.open()
    except Exception:
        log.exception("Could not open the email connection")
        return OutreachLog.objects.create(sent_by=sent_by, audience=audience, subject=subject, message=message, sent=0, failed=len(people))
    try:
        for user in people:
            tail = footer(user) if footer else f"You are getting this because you have a Praana account.\nTo stop these emails: {unsubscribe_url(user)}"
            body = personalise(message, user) + f"\n\n--\n{tail}"
            try:
                EmailMessage(personalise(subject, user), body, settings.DEFAULT_FROM_EMAIL, [user.email], connection=connection).send()
                sent += 1
            except Exception:
                log.exception("Could not send an outreach email to member %s", user.pk)
                failed += 1
    finally:
        connection.close()
    return OutreachLog.objects.create(sent_by=sent_by, audience=audience, subject=subject, message=message, sent=sent, failed=failed)


def check_smtp(host, port, security, username, password):
    """Connect and sign in without sending anything. Returns (ok, plain-English message)."""
    try:
        if security == "ssl":
            server = smtplib.SMTP_SSL(host, port, timeout=10, context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(host, port, timeout=10)
            server.starttls(context=ssl.create_default_context())
        try:
            server.login(username, password)
        finally:
            try:
                server.quit()
            except Exception:
                pass
    except smtplib.SMTPAuthenticationError:
        return False, "The server refused the sign-in. For Gmail, use a 16-letter app password (not your normal password) and check the address."
    except (smtplib.SMTPConnectError, ConnectionRefusedError, TimeoutError, OSError):
        return False, f"Could not reach {host} on port {port}. Check the server and port, and that your host allows outgoing mail on that port."
    except ssl.SSLError:
        return False, "The secure connection failed. Check that the security setting matches the port (587 uses TLS, 465 uses SSL)."
    except smtplib.SMTPException as exc:
        return False, f"The mail server answered with an error: {exc.__class__.__name__}."
    return True, "Connected and signed in. Nothing was sent."


def run_recurring(force=False, now=None):
    """
    Send the recurring upgrade email to every free member if it is switched on and due (or force=True,
    which ignores the switch's schedule but never the switch itself). Returns the log row, or None if nothing was sent.
    """
    row = EmailSettings.load()
    if not row.recurring_enabled or not (force or row.recurring_due):
        return None
    result = send_outreach(free_members(), row.recurring_subject, row.recurring_message, None,
                           "Recurring: free members", limit=None)
    row.recurring_last_at = now or timezone.now()
    row.schedule_next(now=row.recurring_last_at, after_run=True)
    row.save(update_fields=["recurring_last_at", "recurring_next_at", "updated_at"])
    return result
