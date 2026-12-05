"""
"Email the Zoom link" for a live class. The admin presses a button on the class; each member who is allowed in
gets their own email with the link. Pro classes go to Pro members only, so a free member never receives a Pro link.
"""
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

AUDIENCE_PREFIX = "Class link: "
TEST_PREFIX = "Class link test: "


def audience_label(live_class):
    return f"{AUDIENCE_PREFIX}{live_class.title} ({timezone.localtime(live_class.starts_at):%d %b %H:%M})"


def blocked_reason(live_class):
    """Why this class cannot be emailed, or None if it can."""
    if live_class.is_cancelled:
        return "This class is cancelled, so there is no link to send."
    if live_class.status == "completed":
        return "This class has already finished."
    if not live_class.zoom_url:
        return "This class has no Zoom link yet. Add one first."
    return None


def recipients(live_class):
    """
    Active members with a verified email who are allowed in, and who have not switched class reminders off in the app.
    Staff accounts are left out, like every other bulk email (use "Send a test to me" to see the email yourself).
    """
    members = User.objects.filter(is_active=True, is_staff=False, email_verified=True).exclude(settings__class_reminders=False)
    if live_class.access == "pro":
        from plans.models import Subscription  # local import: keeps the apps loosely coupled

        pro_ids = Subscription.objects.filter(current_period_end__gt=timezone.now()).values("user_id")
        members = members.filter(pk__in=pro_ids)
    return members.order_by("pk")


def when_text(live_class):
    start = timezone.localtime(live_class.starts_at)
    return f"{start:%A} {start.day} {start:%B}, {start.strftime('%I:%M %p').lstrip('0')} IST"


def subject_for(live_class):
    return f"Your Zoom link: {live_class.title}"


def message_for(live_class):
    """The email text. {name} is filled in per member by the sender."""
    teacher = f" with {live_class.instructor.name}" if live_class.instructor_id else ""
    return (
        "Hi {name},\n\n"
        f"{live_class.title}{teacher} starts {when_text(live_class)} and runs for {live_class.duration_min} minutes.\n\n"
        f"Join on Zoom: {live_class.zoom_url}\n\n"
        "You can also join from the Live tab in the Praana app. The Join button opens 10 minutes before the start.\n\n"
        "See you on the mat,\nTeam Praana"
    )


def footer(user):
    return "You get this because class reminders are on in your Praana app.\nTo turn them off, open Profile and switch off Class reminders."


def last_sent(live_class):
    """The latest real (not test) send for this class that reached someone, or None. A send that failed for everyone can be retried."""
    from activity.models import OutreachLog

    return OutreachLog.objects.filter(audience=audience_label(live_class), sent__gt=0).first()


def send_link(live_class, sent_by, only_to=None):
    """
    Send the link. only_to (a member) sends one test email to that person instead of the whole audience and is logged
    as a test, so it does not count as "already sent". Returns the OutreachLog row.
    """
    from activity.outreach import send_outreach

    if blocked_reason(live_class):
        raise ValueError(blocked_reason(live_class))
    if only_to is not None:
        members, label = User.objects.filter(pk=only_to.pk), f"{TEST_PREFIX}{live_class.title}"
    else:
        members, label = recipients(live_class), audience_label(live_class)
    return send_outreach(members, subject_for(live_class), message_for(live_class), sent_by, label, limit=None, footer=footer)


# ---------------------------------------------------------------- automatic reminders
REMINDER_CHOICES = [(15, "15 minutes before"), (30, "30 minutes before"), (60, "1 hour before"), (180, "3 hours before"), (1440, "1 day before")]
LOOKAHEAD_DAYS = 7  # how far ahead the "Coming up" list looks


def run_class_reminders(now=None):
    """
    Called by the scheduler (every 15 minutes or so). If the admin has switched reminders on, email the link for every
    class that starts within the chosen time from now and has not had it yet. Returns the list of OutreachLog rows
    (empty if nothing was due or the switch is off). Always records that the scheduler checked.
    """
    from datetime import timedelta

    from activity.models import EmailSettings

    from .models import LiveClass

    now = now or timezone.now()
    row = EmailSettings.load()
    row.class_reminder_last_run_at = now
    row.save(update_fields=["class_reminder_last_run_at"])
    if not row.class_reminder_enabled:
        return []
    due = (LiveClass.objects.filter(is_cancelled=False, starts_at__gt=now, starts_at__lte=now + timedelta(minutes=row.class_reminder_minutes))
           .exclude(zoom_url="").select_related("instructor").order_by("starts_at"))
    sent = []
    for klass in due:
        if last_sent(klass) or not recipients(klass).exists():
            continue
        sent.append(send_link(klass, None))
    return sent


def upcoming_rows(minutes, now=None):
    """The "Coming up" list: next classes, when each one's link goes out, and what will happen."""
    from datetime import timedelta

    from .models import LiveClass

    now = now or timezone.now()
    rows = []
    classes = (LiveClass.objects.filter(starts_at__gt=now, starts_at__lte=now + timedelta(days=LOOKAHEAD_DAYS))
               .select_related("instructor").order_by("starts_at")[:8])
    for klass in classes:
        sends_at = klass.starts_at - timedelta(minutes=minutes)
        previous = last_sent(klass)
        if klass.is_cancelled:
            state, label = "skipped", "Skipped (cancelled)"
        elif not klass.zoom_url:
            state, label = "skipped", "Skipped (no Zoom link)"
        elif previous:
            state, label = "sent", f"Sent to {previous.sent}"
        elif sends_at <= now:
            state, label = "due", "Sends at the next check"
        else:
            state, label = "later", f"Sends {timezone.localtime(sends_at):%a %d %b, %I:%M %p}".replace(" 0", " ")
        rows.append({"klass": klass, "state": state, "label": label, "count": recipients(klass).count(),
                     "when": when_text(klass)})
    return rows
