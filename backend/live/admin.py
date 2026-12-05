from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action

from .models import LiveClass

User = get_user_model()
PAGE_SIZE = 25  # members per page on the class attendance page


def eligible_members(live_class):
    """Members who could have joined: signed up before the class ended and, for a Pro class, on a Pro plan at the class time."""
    members = User.objects.filter(is_active=True, date_joined__lte=live_class.ends_at)
    if live_class.access == "pro":
        members = members.filter(subscriptions__started_at__lte=live_class.starts_at,
                                 subscriptions__current_period_end__gt=live_class.starts_at)
    return members.distinct().order_by("name", "email")


@admin.register(LiveClass)
class LiveClassAdmin(ModelAdmin):
    list_display = ("title", "instructor", "starts_at", "duration_min", "status", "access", "is_cancelled", "attendance", "email_link")
    list_editable = ("access", "is_cancelled")
    list_filter = ("access", "level", "is_cancelled")
    search_fields = ("title",)
    date_hierarchy = "starts_at"
    actions_detail = ["mark_attendance", "email_zoom_link"]

    @action(description="Mark attendance", url_path="mark-attendance")
    def mark_attendance(self, request, object_id):
        return redirect("admin:live_liveclass_attendance", pk=object_id)

    @action(description="Email the Zoom link", url_path="email-zoom-link")
    def email_zoom_link(self, request, object_id):
        return redirect("admin:live_liveclass_email", pk=object_id)

    @admin.display(description="Attendance")
    def attendance(self, obj):
        return format_html('<a href="{}" style="font-weight:600;color:#4a7261">Mark attendance</a>',
                           reverse("admin:live_liveclass_attendance", args=[obj.pk]))

    @admin.display(description="Zoom link email")
    def email_link(self, obj):
        from .class_email import blocked_reason

        if blocked_reason(obj):
            return format_html('<span style="color:#9aa8a1" title="{}">Not available</span>', blocked_reason(obj))
        return format_html('<a href="{}" style="font-weight:600;color:#4a7261">Email link</a>',
                           reverse("admin:live_liveclass_email", args=[obj.pk]))

    def get_urls(self):
        return [
            path("<int:pk>/attendance/", self.admin_site.admin_view(self.attendance_view), name="live_liveclass_attendance"),
            path("<int:pk>/email-link/", self.admin_site.admin_view(self.email_link_view), name="live_liveclass_email"),
        ] + super().get_urls()

    def email_link_view(self, request, pk):
        """Preview who gets the Zoom link, then send it to everyone or only to the admin as a test."""
        from django.contrib import messages

        from . import class_email

        if not self.has_change_permission(request):
            raise PermissionDenied
        klass = get_object_or_404(LiveClass.objects.select_related("instructor"), pk=pk)
        blocked = class_email.blocked_reason(klass)

        if request.method == "POST":
            if blocked:
                messages.error(request, blocked)
            elif request.POST.get("what") == "test":
                result = class_email.send_link(klass, request.user, only_to=request.user)
                if result.sent:
                    messages.success(request, f"Test email sent to {request.user.email}.")
                else:
                    messages.error(request, "The test email could not be sent. Check the Email settings.")
            else:
                result = class_email.send_link(klass, request.user)
                if result.failed:
                    messages.warning(request, f"Sent to {result.sent} members; {result.failed} could not be sent. See the Email log.")
                else:
                    messages.success(request, f"Zoom link emailed to {result.sent} members.")
            return redirect("admin:live_liveclass_email", pk=pk)

        people = class_email.recipients(klass)
        context = {
            **self.admin_site.each_context(request),
            "title": f"Email the Zoom link: {klass.title}", "klass": klass, "blocked": blocked,
            "count": people.count(), "sample": list(people[:5]), "previous": class_email.last_sent(klass),
            "subject": class_email.subject_for(klass), "preview": class_email.message_for(klass).replace("{name}", "Asha"),
            "when": class_email.when_text(klass),
        }
        return TemplateResponse(request, "admin/class_email.html", context)

    def attendance_view(self, request, pk):
        from activity.models import ClassAbsence  # local import: activity.models imports live.models

        if not self.has_change_permission(request):
            raise PermissionDenied
        klass = get_object_or_404(LiveClass, pk=pk)
        members = eligible_members(klass)

        if request.method == "POST":
            member = members.filter(pk=request.POST.get("user") or 0).first()
            if member is None:
                raise PermissionDenied
            gone, _ = ClassAbsence.objects.filter(live_class=klass, user=member).delete()
            if not gone:
                ClassAbsence.objects.create(live_class=klass, user=member)
            return redirect(f"{reverse('admin:live_liveclass_attendance', args=[pk])}?page={request.POST.get('page', '1')}")

        absent_ids = set(ClassAbsence.objects.filter(live_class=klass).values_list("user_id", flat=True))
        page = Paginator(members, PAGE_SIZE).get_page(request.GET.get("page"))
        rows = [{"member": m, "absent": m.pk in absent_ids} for m in page.object_list]
        total = members.count()
        absent = len(absent_ids & set(members.values_list("pk", flat=True)))  # totals cover every page, not just this one
        context = {
            **self.admin_site.each_context(request),
            "title": f"Attendance: {klass.title}", "klass": klass, "rows": rows, "page_obj": page,
            "present": total - absent, "absent": absent,
        }
        return TemplateResponse(request, "admin/class_attendance.html", context)
