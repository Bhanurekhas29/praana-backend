from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from catalog.models import Asana, Video
from live.models import LiveClass

from .models import Badge, PracticeLog

MAX_DAYS_BACK = 7
MAX_MINUTES_PER_PRACTICE = 240


class PracticeCreateSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=PracticeLog.Kind.choices)
    minutes = serializers.IntegerField(min_value=1, max_value=MAX_MINUTES_PER_PRACTICE)
    practiced_on = serializers.DateField(required=False)
    video_id = serializers.IntegerField(required=False)
    asana_id = serializers.IntegerField(required=False)
    live_class_id = serializers.IntegerField(required=False)

    ID_FIELD_FOR = {"video": "video_id", "asana": "asana_id", "live_class": "live_class_id"}

    def validate(self, attrs):
        kind = attrs["kind"]

        # a video practice names a video, an asana practice an asana, and so on; breathing names nothing
        for k, field in self.ID_FIELD_FOR.items():
            if k == kind and field not in attrs:
                raise serializers.ValidationError({field: f"This is needed for a {kind.replace('_', ' ')} practice."})
            if k != kind and field in attrs:
                raise serializers.ValidationError({field: f"Not allowed for a {kind.replace('_', ' ')} practice."})

        today = timezone.localdate()
        day = attrs.setdefault("practiced_on", today)
        if day > today:
            raise serializers.ValidationError({"practiced_on": "A practice cannot be in the future."})
        if day < today - timedelta(days=MAX_DAYS_BACK):
            raise serializers.ValidationError({"practiced_on": f"You can only log the last {MAX_DAYS_BACK} days."})

        if kind == "video":
            attrs["video"] = Video.objects.filter(pk=attrs["video_id"], is_published=True).first()
            if attrs["video"] is None:
                raise serializers.ValidationError({"video_id": "Video not found."})
        elif kind == "asana":
            attrs["asana"] = Asana.objects.filter(pk=attrs["asana_id"], is_published=True).first()
            if attrs["asana"] is None:
                raise serializers.ValidationError({"asana_id": "Asana not found."})
        elif kind == "live_class":
            live = LiveClass.objects.filter(pk=attrs["live_class_id"], is_cancelled=False).first()
            if live is None:
                raise serializers.ValidationError({"live_class_id": "Class not found."})
            opens = live.starts_at - timedelta(minutes=settings.LIVE_JOIN_EARLY_MINUTES)
            if timezone.now() < opens:
                raise serializers.ValidationError({"live_class_id": "This class has not started yet."})
            if PracticeLog.objects.filter(user=self.context["request"].user, live_class=live).exists():
                raise serializers.ValidationError({"live_class_id": "You have already logged this class."})
            attrs["live_class"] = live
        return attrs


class PracticeLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeLog
        fields = ("id", "kind", "minutes", "practiced_on", "video_id", "asana_id", "live_class_id")


class BadgeBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Badge
        fields = ("code", "name", "description", "icon")


class FavoriteInputSerializer(serializers.Serializer):
    item_type = serializers.ChoiceField(choices=["video", "asana"])
    item_id = serializers.IntegerField(min_value=1)
