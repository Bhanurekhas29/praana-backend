from datetime import date, timedelta

import re

from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Sum
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.decorators import action
from unfold.widgets import UnfoldAdminPasswordToggleWidget

from . import email_hub, outreach
from .models import Badge, DailyAttendance, EmailSettings, FavoriteAsana, FavoriteVideo, OutreachLog, PracticeLog, UserBadge, VideoProgress
from .services import WEEKDAYS, day_status, joined_day

User = get_user_model()
PAGE_SIZE = 20  # members per page in the week grid


@admin.register(Badge)
class BadgeAdmin(ModelAdmin):
    list_display = ("name", "code", "description")


@admin.register(PracticeLog)
class PracticeLogAdmin(ModelAdmin):
    list_display = ("user", "kind", "minutes", "practiced_on")
    list_filter = ("kind",)


@admin.register(DailyAttendance)
class DailyAttendanceAdmin(ModelAdmin):
    """Records are made by sign-ins. The week grid (sidebar: Attendance) is the easy way to correct them."""
    list_display = ("user", "day", "status", "source")
    list_filter = ("status", "source", "day")
    search_fields = ("user__email", "user__name")
    date_hierarchy = "day"
    autocomplete_fields = ("user",)

    def save_model(self, request, obj, form, change):
        obj.source = DailyAttendance.Source.ADMIN  # edited here, so a later sign-in must not undo it
        super().save_model(request, obj, form, change)

    def get_urls(self):
        return [
            path("grid/", self.admin_site.admin_view(self.grid_view), name="activity_attendance_grid"),
            path("reach-out/", self.admin_site.admin_view(lambda request: redirect("admin:activity_emailsettings_changelist")),
                 name="activity_reach_out"),  # the old Send email page now lives in the Email settings overview
        ] + super().get_urls()

    def grid_view(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        today = timezone.localdate()

        if request.method == "POST":
            try:
                user = User.objects.get(pk=int(request.POST["user"]), is_active=True)
                day = date.fromisoformat(request.POST["day"])
            except (KeyError, ValueError, User.DoesNotExist):
                raise PermissionDenied
            current = DailyAttendance.objects.filter(user=user, day=day).first()
            minutes = PracticeLog.objects.filter(user=user, practiced_on=day).aggregate(m=Sum("minutes"))["m"] or 0
            shown = day_status(day, today, joined_day(user), current.status if current else None, minutes)
            if shown in ("upcoming", "none"):
                raise PermissionDenied
            new = "absent" if shown == "present" else "present"
            DailyAttendance.objects.update_or_create(user=user, day=day, defaults={"status": new, "source": "admin"})
            return redirect(f"{reverse('admin:activity_attendance_grid')}?week={request.POST.get('week', '')}&page={request.POST.get('page', '1')}")

        try:
            anchor = date.fromisoformat(request.GET.get("week", ""))
        except ValueError:
            anchor = today
        monday = anchor - timedelta(days=anchor.weekday())
        days = [monday + timedelta(days=i) for i in range(7)]

        page = Paginator(User.objects.filter(is_active=True).order_by("name", "email"), PAGE_SIZE).get_page(request.GET.get("page"))
        members = list(page.object_list)
        rows = {(a.user_id, a.day): a for a in DailyAttendance.objects.filter(day__gte=days[0], day__lte=days[-1])}
        minutes = {(r["user_id"], r["practiced_on"]): r["m"] for r in PracticeLog.objects.filter(
            practiced_on__gte=days[0], practiced_on__lte=days[-1]).values("user_id", "practiced_on").annotate(m=Sum("minutes"))}

        table = []
        for member in members:
            joined = joined_day(member)
            cells, present, absent = [], 0, 0
            for d in days:
                rec = rows.get((member.pk, d))
                state = day_status(d, today, joined, rec.status if rec else None, minutes.get((member.pk, d), 0))
                present += state == "present"
                absent += state == "absent"
                cells.append({"day": d, "state": state, "edited": bool(rec and rec.source == "admin"),
                              "editable": state not in ("upcoming", "none")})
            table.append({"member": member, "cells": cells, "present": present, "absent": absent})

        context = {
            **self.admin_site.each_context(request),
            "title": "Attendance",
            "days": [{"day": d, "label": WEEKDAYS[i]} for i, d in enumerate(days)],
            "table": table,
            "page_obj": page, "week": monday.isoformat(),
            "prev_week": (monday - timedelta(days=7)).isoformat(),
            "next_week": (monday + timedelta(days=7)).isoformat(),
            "this_week": today.isoformat(),
            "range": f"{days[0]:%d %b} to {days[-1]:%d %b %Y}",
        }
        return TemplateResponse(request, "admin/attendance_grid.html", context)


admin.site.register(UserBadge, ModelAdmin)
admin.site.register(FavoriteAsana, ModelAdmin)
admin.site.register(FavoriteVideo, ModelAdmin)
admin.site.register(VideoProgress, ModelAdmin)


@admin.register(OutreachLog)
class OutreachLogAdmin(ModelAdmin):
    """A history of the emails sent from the Reach out page. Read only."""
    list_display = ("created_at", "subject", "audience", "sent", "failed", "sent_by")
    readonly_fields = ("sent_by", "audience", "subject", "message", "sent", "failed", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


HOST_RE = re.compile(r"^(?=.{1,190}$)([A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
GMAIL_PASSWORD_RE = re.compile(r"^[a-z]{16}$")
GMAIL_HELP = ("A Gmail app password is 16 letters. Create one at Google Account, Security, App passwords "
              "(2-Step Verification must be on). Your normal Gmail password will not work.")


class EmailSettingsForm(forms.ModelForm):
    smtp_password = forms.CharField(
        label="App password", required=False, strip=True, max_length=256,
        widget=UnfoldAdminPasswordToggleWidget(render_value=False, attrs={"autocomplete": "new-password"}),
        help_text="Paste the 16-letter Gmail app password (spaces are fine). Saved encrypted and never shown again. Leave blank to keep the saved one.")
    clear_smtp_password = forms.BooleanField(label="Remove the saved password", required=False)

    class Meta:
        model = EmailSettings
        fields = "__all__"

    def clean_smtp_host(self):
        host = self.cleaned_data["smtp_host"].strip().lower()
        if not HOST_RE.match(host):
            raise forms.ValidationError("Enter a server name like smtp.gmail.com (no http://, no spaces, no port).")
        return host

    def clean_smtp_from_name(self):
        name = self.cleaned_data["smtp_from_name"].strip()
        if re.search(r"[\r\n<>\"]", name):
            raise forms.ValidationError("The sender name cannot contain line breaks, quotes or angle brackets.")
        return name or "Praana"

    def clean_smtp_password(self):
        pw = re.sub(r"[\s\u00a0]", "", self.cleaned_data.get("smtp_password", ""))  # Google shows it as 4 groups of 4 letters
        if pw and re.search(r"[\x00-\x1f\x7f]", pw):
            raise forms.ValidationError("The password contains characters that are not allowed.")
        return pw

    def clean(self):
        data = super().clean()
        stored = bool(self.instance.smtp_password_encrypted)
        new_pw, clear = data.get("smtp_password", ""), data.get("clear_smtp_password")
        will_have_pw = bool(new_pw) or (stored and not clear)
        host, port, security = data.get("smtp_host"), data.get("smtp_port"), data.get("smtp_security")
        if new_pw and host == "smtp.gmail.com" and not GMAIL_PASSWORD_RE.match(new_pw):
            self.add_error("smtp_password", GMAIL_HELP)
        if host and port and security:
            if security == "ssl" and port != 465:
                self.add_error("smtp_port", "SSL uses port 465. Use port 587 with TLS (STARTTLS) instead, or change the port.")
            if security == "starttls" and port == 465:
                self.add_error("smtp_security", "Port 465 needs SSL. Pick SSL, or use port 587.")
        if data.get("smtp_enabled"):
            if not data.get("smtp_username"):
                self.add_error("smtp_username", "Enter the Gmail address you sign in with.")
            if not will_have_pw:
                self.add_error("smtp_password", "Enter the app password before switching this on.")
        return data


@admin.register(EmailSettings)
class EmailSettingsAdmin(ModelAdmin):
    """One settings page: how emails are sent, the bulk-email switch and the recurring email to free members. Superusers only (it holds a password)."""
    form = EmailSettingsForm
    fieldsets = (
        ("How emails are sent (SMTP / Gmail)", {
            "fields": ("smtp_enabled", "smtp_host", "smtp_port", "smtp_security", "smtp_username", "smtp_from_name",
                       "smtp_password", "clear_smtp_password", "smtp_status"),
            "description": "Use your own Gmail account to send every email from the app. Gmail allows about 500 emails a day "
                           "(2,000 for Google Workspace). Some hosts, including Render's free plan, block SMTP ports; if the connection test "
                           "fails there, leave this off and use the server's email service instead.",
        }),
        ("Bulk email (sent by hand)", {
            "fields": ("bulk_enabled",),
            "description": "Messages are written and sent from Email settings, on the overview page. This switch must be on for a group send to go out.",
        }),
        ("Recurring upgrade email (free members only)", {
            "fields": ("recurring_enabled", "recurring_subject", "recurring_message", "recurring_every_days", "recurring_weekday", "recurring_time", "schedule_summary"),
            "description": "Goes to free members only, to encourage them to go Pro. Pro members and members who unsubscribed never get it. Write {name} for the member's first name.",
        }),
    )
    readonly_fields = ("schedule_summary", "smtp_status")
    actions_detail = ["test_smtp_connection", "send_test_to_me", "send_to_free_now"]

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        if not request.user.is_superuser:
            raise PermissionDenied
        return email_hub.hub(request, self.admin_site)  # the friendly overview; the full form is "Change account" / Advanced

    @admin.display(description="Status")
    def smtp_status(self, obj):
        saved = "A password is saved (encrypted, hidden)." if obj.smtp_password_encrypted else "No password saved yet."
        if obj.smtp_password_encrypted and obj.smtp_password is None:
            saved = "A saved password can no longer be read (the encryption key changed). Enter it again."
        live = "All emails are sent through this account." if obj.smtp_ready else "Not in use: emails go through the server's own email service."
        return f"{saved} {live}"

    @admin.display(description="Schedule")
    def schedule_summary(self, obj):
        if not obj.recurring_enabled:
            return "Switched off. Nothing is sent automatically."
        nxt = timezone.localtime(obj.recurring_next_at).strftime("%d %b %Y, %I:%M %p") if obj.recurring_next_at else "set when you save"
        last = timezone.localtime(obj.recurring_last_at).strftime("%d %b %Y, %I:%M %p") if obj.recurring_last_at else "never"
        return f"Next send: {nxt} (Indian time). Last sent: {last}. Free members who would get it today: {outreach.free_members().count()}."

    def save_model(self, request, obj, form, change):
        if {"recurring_enabled", "recurring_every_days", "recurring_time"} & set(form.changed_data) or (obj.recurring_enabled and not obj.recurring_next_at):
            obj.schedule_next()  # a new switch or schedule: pick the next send time from now
        if form.cleaned_data.get("clear_smtp_password"):
            obj.set_smtp_password("")
        elif form.cleaned_data.get("smtp_password"):
            obj.set_smtp_password(form.cleaned_data["smtp_password"])  # encrypted before it touches the database
        super().save_model(request, obj, form, change)

    @action(description="Test the SMTP connection", url_path="test-smtp")
    def test_smtp_connection(self, request, object_id):
        row = EmailSettings.load()
        password = row.smtp_password
        if not (row.smtp_host and row.smtp_username and password):
            messages.error(request, "Save the Gmail address and app password first, then test.")
        else:
            ok, text = outreach.check_smtp(row.smtp_host, row.smtp_port, row.smtp_security, row.smtp_username, password)
            (messages.success if ok else messages.error)(request, text)
        return redirect("admin:activity_emailsettings_change", object_id)

    @action(description="Send a test to me", url_path="send-test")
    def send_test_to_me(self, request, object_id):
        row = EmailSettings.load()
        me = User.objects.filter(pk=request.user.pk)
        result = outreach.send_outreach(me, "[Test] " + row.recurring_subject, row.recurring_message, request.user, "Test to myself")
        messages.success(request, f"Test email sent to {request.user.email}.") if result.sent else messages.error(request, "The test email could not be sent.")
        return redirect("admin:activity_emailsettings_change", object_id)

    @action(description="Send to all free members now", url_path="send-now")
    def send_to_free_now(self, request, object_id):
        row = EmailSettings.load()
        if not row.recurring_enabled:
            messages.error(request, "Switch on the recurring email first, then save.")
        else:
            result = outreach.run_recurring(force=True)
            messages.success(request, f"Sent to {result.sent} free member(s)." + (f" {result.failed} could not be reached." if result.failed else ""))
        return redirect("admin:activity_emailsettings_change", object_id)
