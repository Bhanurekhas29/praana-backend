from django.contrib import admin
from django.utils import timezone
from unfold.admin import ModelAdmin

from .models import Faq, SupportRequest


@admin.register(Faq)
class FaqAdmin(ModelAdmin):
    list_display = ("question", "sort_order", "is_active")
    list_editable = ("sort_order", "is_active")
    search_fields = ("question", "answer")


@admin.register(SupportRequest)
class SupportRequestAdmin(ModelAdmin):
    list_display = ("reference", "user", "topic", "status", "created_at")
    list_filter = ("status", "topic")
    search_fields = ("user__email", "user__name", "message")
    readonly_fields = ("user", "topic", "message", "created_at", "replied_at")
    fields = ("user", "topic", "message", "created_at", "status", "reply", "replied_at")

    def save_model(self, request, obj, form, change):
        if "reply" in form.changed_data and obj.reply.strip():
            obj.replied_at = timezone.now()
            if obj.status == SupportRequest.Status.OPEN:
                obj.status = SupportRequest.Status.ANSWERED
        super().save_model(request, obj, form, change)
