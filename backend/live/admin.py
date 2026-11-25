from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import LiveClass


@admin.register(LiveClass)
class LiveClassAdmin(ModelAdmin):
    list_display = ("title", "instructor", "starts_at", "duration_min", "status", "access", "is_cancelled")
    list_editable = ("access", "is_cancelled")
    list_filter = ("access", "level", "is_cancelled")
    search_fields = ("title",)
    date_hierarchy = "starts_at"
