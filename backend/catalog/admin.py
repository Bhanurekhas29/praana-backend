from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from .thumbnails import fetch_youtube_thumbnail
from .models import Asana, AsanaCategory, AsanaStep, Benefit, Instructor, Video, VideoCategory


@admin.register(Instructor)
class InstructorAdmin(ModelAdmin):
    list_display = ("name", "title", "is_active")
    search_fields = ("name",)


admin.site.register(AsanaCategory, ModelAdmin)
admin.site.register(VideoCategory, ModelAdmin)
admin.site.register(Benefit, ModelAdmin)


class StepInline(TabularInline):
    model = AsanaStep
    extra = 1
    fields = ("step_no", "title", "instruction", "breathing_cue", "hold_seconds", "image", "photo")
    readonly_fields = ("photo",)

    @admin.display(description="Photo")
    def photo(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" alt="" style="height:64px;border-radius:8px">', obj.image.url)
        return "No photo yet"


@admin.register(Asana)
class AsanaAdmin(ModelAdmin):
    list_display = ("name", "sanskrit_name", "category", "level", "duration_min", "access", "photos", "is_published")
    list_editable = ("access", "is_published")  # flip Free / Pro right in the list
    list_filter = ("access", "category", "level", "is_published")
    search_fields = ("name", "sanskrit_name")
    filter_horizontal = ("benefits",)
    inlines = [StepInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("steps")

    @admin.display(description="Photos")
    def photos(self, obj):
        """Which poses still need photos: the cover, and one for every step."""
        steps = list(obj.steps.all())
        have = sum(1 for step in steps if step.image)
        complete = bool(obj.cover_image) and have == len(steps)
        colours = "background:#E3EDE7;color:#2F5D4C" if complete else "background:#FBEBD2;color:#8A5A12"
        return format_html('<span style="{};font-weight:600;font-size:11px;padding:3px 10px;border-radius:10px">{}</span>', colours,
                           f"Cover {'yes' if obj.cover_image else 'no'}, steps {have}/{len(steps)}")


@admin.register(Video)
class VideoAdmin(ModelAdmin):
    list_display = ("title", "category", "instructor", "level", "access", "is_featured", "view_count", "is_published")
    list_editable = ("access", "is_featured", "is_published")
    list_filter = ("access", "category", "level", "is_published")
    search_fields = ("title",)
    actions = ["fetch_thumbnails"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        try:  # a new YouTube video with no picture gets its thumbnail automatically (best effort)
            fetch_youtube_thumbnail(obj)
        except Exception:
            pass

    @admin.action(description="Fetch thumbnail from YouTube (for videos with no picture)")
    def fetch_thumbnails(self, request, queryset):
        done = sum(1 for video in queryset if fetch_youtube_thumbnail(video))
        self.message_user(request, f"Added {done} thumbnail(s).")
