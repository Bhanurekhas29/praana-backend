"""
The Email settings overview: one page, three steps (connect your email, send a message, automatic upgrade email).
Each button posts here with an `action`; nothing is sent until a send button is pressed.
"""
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone

from live import class_email

from . import outreach
from .models import EmailSettings, OutreachLog

User = get_user_model()

FREQUENCIES = [(1, "every day"), (3, "every 3 days"), (7, "every week"), (14, "every 2 weeks"), (30, "every 30 days")]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DEFAULT_SUBJECT = "We miss you at Praana"
DEFAULT_MESSAGE = (
    "Hi {name},\n\n"
    "We have not seen you on the mat for a while. A few calm minutes today can make a big difference. "
    "Your classes and videos are waiting for you.\n\n"
    "With care,\nTeam Praana"
)


def _clean_filters(data):
    plan = data.get("plan") if data.get("plan") in dict(outreach.PLAN_CHOICES) else "all"
    try:
        days = int(data.get("days"))
    except (TypeError, ValueError):
        days = 7
    return plan, (days if days in outreach.DAY_CHOICES else 7)


def _hub_url(plan, days):
    return f"{reverse('admin:activity_emailsettings_changelist')}?plan={plan}&days={days}"


def _context(request, admin_site, row, plan, days, subject, message):
    audience = outreach.inactive_members(plan, days)
    members = outreach.sendable(audience)
    total = members.count()
    sample = members.first()
    sample_name = (sample.name.split(" ")[0] if sample and sample.name else "Asha")
    free_count = outreach.free_members().count()
    when = lambda dt: timezone.localtime(dt).strftime("%a %d %b, %I:%M %p").replace(" 0", " ") if dt else None
    return {
        **admin_site.each_context(request),
        "title": "Email settings", "row": row,
        # step 1
        "smtp_on": row.smtp_ready, "smtp_has_password": bool(row.smtp_password_encrypted),
        "smtp_unreadable": bool(row.smtp_password_encrypted) and row.smtp_password is None,
        # step 2
        "plan": plan, "days": days, "plans": outreach.PLAN_CHOICES, "day_choices": outreach.DAY_CHOICES,
        "total": total, "skipped": audience.filter(email_verified=False).count(),
        "names": [u.name or u.email for u in members[:5]],
        "subject": subject, "message": message,
        "preview": outreach.personalise(message, type("P", (), {"name": sample_name})()),
        "max_send": outreach.MAX_PER_SEND,
        # step 3
        "frequencies": FREQUENCIES, "weekdays": list(enumerate(WEEKDAYS)),
        "free_count": free_count, "next_at": when(row.recurring_next_at), "last_at": when(row.recurring_last_at),
        "recurring_preview": outreach.personalise(row.recurring_message, type("P", (), {"name": sample_name})()),
        "recent": OutreachLog.objects.all()[:5],
        # step 4
        "reminder_choices": class_email.REMINDER_CHOICES,
        "class_rows": class_email.upcoming_rows(row.class_reminder_minutes),
        "cron_ready": bool(settings.CRON_SECRET), "checked_at": when(row.class_reminder_last_run_at),
        "checked_recently": bool(row.class_reminder_last_run_at and timezone.now() - row.class_reminder_last_run_at < timedelta(hours=1)),
    }


def hub(request, admin_site):
    row = EmailSettings.load()
    data = request.POST if request.method == "POST" else request.GET
    plan, days = _clean_filters(data)
    subject = data.get("subject", "").strip() or DEFAULT_SUBJECT
    message = data.get("message", "").strip() or DEFAULT_MESSAGE
    keep_typed = False  # True when a mistake means the page must show what was typed again

    if request.method == "POST":
        action = request.POST.get("action", "")

        if action == "test_connection":
            password = row.smtp_password
            if not (row.smtp_host and row.smtp_username and password):
                messages.error(request, "Save your Gmail address and app password first (Change account), then test.")
            else:
                ok, text = outreach.check_smtp(row.smtp_host, row.smtp_port, row.smtp_security, row.smtp_username, password)
                (messages.success if ok else messages.error)(request, text)

        elif action == "toggle_bulk":
            row.bulk_enabled = request.POST.get("on") == "1"
            row.save(update_fields=["bulk_enabled", "updated_at"])
            messages.success(request, "Bulk email is on." if row.bulk_enabled else "Bulk email is off. Nothing can be sent to a group.")
            keep_typed = True  # do not wipe a message that is half written

        elif action == "refresh":
            keep_typed = True  # the audience changed: show the new count with the same words

        elif action in ("bulk_test", "bulk_send"):
            if not request.POST.get("subject", "").strip() or not request.POST.get("message", "").strip():
                messages.error(request, "Write a subject and a message first.")
                keep_typed = True
            elif action == "bulk_test":
                me = User.objects.filter(pk=request.user.pk)
                result = outreach.send_outreach(me, "[Test] " + subject, message, request.user, "Test to myself")
                (messages.success if result.sent else messages.error)(
                    request, f"Test email sent to {request.user.email}." if result.sent else "The test email could not be sent.")
                keep_typed = True
            elif not row.bulk_enabled:
                messages.error(request, "Bulk email is switched off. Turn it on first.")
                keep_typed = True
            else:
                members = outreach.sendable(outreach.inactive_members(plan, days))
                audience = f"{dict(outreach.PLAN_CHOICES)[plan]}, no visit for {days}+ days"
                result = outreach.send_outreach(members, subject, message, request.user, audience)
                if result.failed:
                    messages.warning(request, f"Sent to {result.sent} member(s). {result.failed} could not be reached.")
                else:
                    messages.success(request, f"Sent to {result.sent} member(s).")
                if members.count() > outreach.MAX_PER_SEND:
                    messages.info(request, f"Only the first {outreach.MAX_PER_SEND} were sent. Send again for the rest.")

        elif action == "toggle_recurring":
            row.recurring_enabled = request.POST.get("on") == "1"
            row.schedule_next()
            row.save(update_fields=["recurring_enabled", "recurring_next_at", "updated_at"])
            messages.success(request, "The automatic upgrade email is on." if row.recurring_enabled else "The automatic upgrade email is off.")

        elif action == "save_recurring":
            r_subject, r_message = request.POST.get("r_subject", "").strip(), request.POST.get("r_message", "").strip()
            try:
                every = int(request.POST.get("r_every", ""))
                weekday = request.POST.get("r_weekday", "")
                weekday = int(weekday) if weekday != "" else None
                at = datetime.strptime(request.POST.get("r_time", ""), "%H:%M").time()
            except ValueError:
                messages.error(request, "Choose how often, which day and a valid time.")
            else:
                if not r_subject or not r_message:
                    messages.error(request, "Write a subject and a message for the automatic email.")
                elif every not in dict(FREQUENCIES) or (weekday is not None and not 0 <= weekday <= 6):
                    messages.error(request, "Choose one of the listed options.")
                else:
                    row.recurring_subject, row.recurring_message = r_subject[:190], r_message
                    row.recurring_every_days, row.recurring_time = every, at
                    row.recurring_weekday = weekday if every % 7 == 0 else None
                    row.schedule_next()
                    row.save()
                    messages.success(request, "Saved.")

        elif action == "recurring_test":
            me = User.objects.filter(pk=request.user.pk)
            result = outreach.send_outreach(me, "[Test] " + row.recurring_subject, row.recurring_message, request.user, "Test to myself")
            (messages.success if result.sent else messages.error)(
                request, f"Test email sent to {request.user.email}." if result.sent else "The test email could not be sent.")

        elif action == "recurring_send_now":
            if not row.recurring_enabled:
                messages.error(request, "Switch on the automatic email first.")
            else:
                result = outreach.run_recurring(force=True)
                messages.success(request, f"Sent to {result.sent} free member(s)." + (f" {result.failed} could not be reached." if result.failed else ""))

        elif action == "toggle_class_reminders":
            row.class_reminder_enabled = request.POST.get("on") == "1"
            row.save(update_fields=["class_reminder_enabled", "updated_at"])
            messages.success(request, "Automatic Zoom link emails are on." if row.class_reminder_enabled else "Automatic Zoom link emails are off.")

        elif action == "save_class_reminders":
            try:
                minutes = int(request.POST.get("c_minutes", ""))
            except ValueError:
                minutes = 0
            if minutes not in dict(class_email.REMINDER_CHOICES):
                messages.error(request, "Choose one of the listed times.")
            else:
                row.class_reminder_minutes = minutes
                row.save(update_fields=["class_reminder_minutes", "updated_at"])
                messages.success(request, "Saved.")

        elif action == "class_reminders_check":
            if not row.class_reminder_enabled:
                messages.error(request, "Switch on the automatic Zoom link emails first.")
            else:
                sent = class_email.run_class_reminders()
                if sent:
                    messages.success(request, f"Sent the link for {len(sent)} class(es), to {sum(r.sent for r in sent)} member(s).")
                else:
                    messages.info(request, "Nothing is due yet. Classes get their link once they are inside the time you chose.")

        if not keep_typed:
            return redirect(_hub_url(plan, days))
        # a mistake or a test: show the page again with the words the admin typed

    return TemplateResponse(request, "admin/email_hub.html", _context(request, admin_site, row, plan, days, subject, message))
