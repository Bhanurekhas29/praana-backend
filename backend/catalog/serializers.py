from rest_framework import serializers

from core.access import is_locked

from .models import Asana, AsanaCategory, AsanaStep, Video, VideoCategory


def mmss(seconds):
    h, rest = divmod(int(seconds), 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class CategorySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    count = serializers.IntegerField()  # how many published items are in it


class LockedMixin(serializers.Serializer):
    locked = serializers.SerializerMethodField()

    def get_locked(self, obj):
        return is_locked(obj.access, self.context["request"])


# ------------------------------------------------------------------ asanas
class AsanaListSerializer(LockedMixin, serializers.ModelSerializer):
    category = serializers.CharField(source="category.name")
    category_id = serializers.IntegerField()
    level_label = serializers.CharField(source="get_level_display")
    duration_text = serializers.SerializerMethodField()
    cover_image = serializers.ImageField(read_only=True)

    class Meta:
        model = Asana
        fields = ("id", "name", "sanskrit_name", "category", "category_id", "level", "level_label",
                  "duration_min", "duration_text", "access", "locked", "cover_image")

    def get_duration_text(self, obj):
        return f"{obj.duration_min} min"


class AsanaStepSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(read_only=True)
    hold_seconds = serializers.SerializerMethodField()  # always a number, so the app never has to guess

    class Meta:
        model = AsanaStep
        fields = ("step_no", "title", "instruction", "breathing_cue", "image", "hold_seconds")

    def get_hold_seconds(self, obj):
        return obj.effective_seconds(len(obj.asana.steps.all()))


class AsanaDetailSerializer(AsanaListSerializer):
    benefits = serializers.SerializerMethodField()
    steps = AsanaStepSerializer(many=True, read_only=True)
    is_favorite = serializers.SerializerMethodField()

    class Meta(AsanaListSerializer.Meta):
        fields = AsanaListSerializer.Meta.fields + ("benefits", "safety_tip", "steps", "is_favorite")

    def get_benefits(self, obj):
        return [b.name for b in obj.benefits.all()]  # prefetched in the view

    def get_is_favorite(self, obj):
        return bool(self.context.get("is_favorite", False))


# ------------------------------------------------------------------ videos
class InstructorBriefSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    title = serializers.CharField()


class VideoListSerializer(LockedMixin, serializers.ModelSerializer):
    """Never includes video_url: the link is only sent by the detail endpoint, and only if unlocked."""
    category = serializers.CharField(source="category.name")
    category_id = serializers.IntegerField()
    instructor = InstructorBriefSerializer(read_only=True)
    level_label = serializers.CharField(source="get_level_display")
    duration_text = serializers.SerializerMethodField()
    thumbnail = serializers.ImageField(read_only=True)
    provider = serializers.CharField(read_only=True)  # "youtube", "vimeo", "bunny" or "other": only the name, never the link

    class Meta:
        model = Video
        fields = ("id", "title", "category", "category_id", "instructor", "level", "level_label",
                  "duration_seconds", "duration_text", "access", "locked", "thumbnail", "is_featured", "provider")

    def get_duration_text(self, obj):
        return mmss(obj.duration_seconds)


class VideoDetailSerializer(VideoListSerializer):
    progress = serializers.SerializerMethodField()
    up_next = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta(VideoListSerializer.Meta):
        fields = VideoListSerializer.Meta.fields + ("description", "credit", "video_url", "view_count", "progress", "up_next", "is_favorite")

    def get_is_favorite(self, obj):
        return bool(self.context.get("is_favorite", False))

    def get_progress(self, obj):
        row = self.context.get("progress")
        if not row:
            return {"seconds_watched": 0, "completed": False}
        return {"seconds_watched": row.seconds_watched, "completed": row.completed}

    def get_up_next(self, obj):
        return VideoListSerializer(self.context.get("up_next", []), many=True, context=self.context).data


class ContinueWatchingSerializer(VideoListSerializer):
    seconds_watched = serializers.IntegerField(source="my_seconds", read_only=True)
    percent = serializers.SerializerMethodField()

    class Meta(VideoListSerializer.Meta):
        fields = VideoListSerializer.Meta.fields + ("seconds_watched", "percent")

    def get_percent(self, obj):
        if not obj.duration_seconds:
            return 0
        return min(100, round(obj.my_seconds * 100 / obj.duration_seconds))


class ProgressSerializer(serializers.Serializer):
    seconds_watched = serializers.IntegerField(min_value=0)
    completed = serializers.BooleanField(required=False, default=False)
