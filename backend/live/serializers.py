from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from catalog.serializers import InstructorBriefSerializer
from core.access import is_locked

from .models import LiveClass

JOIN_EARLY_MINUTES = getattr(settings, "LIVE_JOIN_EARLY_MINUTES", 10)


class LiveClassSerializer(serializers.ModelSerializer):
    """
    zoom_url is sent only when the member may open the class (not locked, not cancelled).
    A locked Pro class shows its title and time, but never its Zoom link.
    """
    instructor = InstructorBriefSerializer(read_only=True)
    level_label = serializers.CharField(source="get_level_display")
    ends_at = serializers.DateTimeField(read_only=True)
    status = serializers.CharField(read_only=True)
    locked = serializers.SerializerMethodField()
    join_opens_at = serializers.SerializerMethodField()
    can_join = serializers.SerializerMethodField()
    zoom_url = serializers.SerializerMethodField()

    class Meta:
        model = LiveClass
        fields = ("id", "title", "instructor", "level", "level_label", "starts_at", "ends_at", "duration_min",
                  "access", "locked", "status", "join_opens_at", "can_join", "zoom_url")

    def get_locked(self, obj):
        return is_locked(obj.access, self.context["request"])

    def get_join_opens_at(self, obj):
        return serializers.DateTimeField().to_representation(obj.starts_at - timedelta(minutes=JOIN_EARLY_MINUTES))

    def get_can_join(self, obj):
        """The Join button turns on 10 minutes before the start and stays on until the class ends."""
        if self.get_locked(obj) or obj.status not in ("upcoming", "live"):
            return False
        return timezone.now() >= obj.starts_at - timedelta(minutes=JOIN_EARLY_MINUTES)

    def get_zoom_url(self, obj):
        if self.get_locked(obj) or obj.is_cancelled:
            return None
        return obj.zoom_url
