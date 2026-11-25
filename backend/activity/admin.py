from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Badge, FavoriteAsana, FavoriteVideo, PracticeLog, UserBadge, VideoProgress


@admin.register(Badge)
class BadgeAdmin(ModelAdmin):
    list_display = ("name", "code", "description")


@admin.register(PracticeLog)
class PracticeLogAdmin(ModelAdmin):
    list_display = ("user", "kind", "minutes", "practiced_on")
    list_filter = ("kind",)


admin.site.register(UserBadge, ModelAdmin)
admin.site.register(FavoriteVideo, ModelAdmin)
admin.site.register(FavoriteAsana, ModelAdmin)
admin.site.register(VideoProgress, ModelAdmin)
