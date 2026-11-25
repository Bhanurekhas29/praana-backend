from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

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


@admin.register(Asana)
class AsanaAdmin(ModelAdmin):
    list_display = ("name", "sanskrit_name", "category", "level", "duration_min", "access", "is_published")
    list_editable = ("access", "is_published")  # flip Free / Pro right in the list
    list_filter = ("access", "category", "level", "is_published")
    search_fields = ("name", "sanskrit_name")
    filter_horizontal = ("benefits",)
    inlines = [StepInline]


@admin.register(Video)
class VideoAdmin(ModelAdmin):
    list_display = ("title", "category", "instructor", "level", "access", "is_featured", "view_count", "is_published")
    list_editable = ("access", "is_featured", "is_published")
    list_filter = ("access", "category", "level", "is_published")
    search_fields = ("title",)
