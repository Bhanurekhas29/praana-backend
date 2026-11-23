from django.contrib import admin

from .models import Album, Photo


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = ("name", "sort_order")


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ("caption", "album", "created_at")
    list_filter = ("album",)
    search_fields = ("caption",)
