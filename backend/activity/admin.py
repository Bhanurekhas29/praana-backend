from django.contrib import admin

from .models import Badge, FavoriteAsana, FavoriteVideo, PracticeLog, UserBadge, VideoProgress


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "description")


@admin.register(PracticeLog)
class PracticeLogAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "minutes", "practiced_on")
    list_filter = ("kind",)


admin.site.register(UserBadge)
admin.site.register(FavoriteVideo)
admin.site.register(FavoriteAsana)
admin.site.register(VideoProgress)
