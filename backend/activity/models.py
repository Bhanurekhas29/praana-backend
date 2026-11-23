"""What each member does in the app: favourites, watch progress, practice, badges."""
from django.conf import settings
from django.db import models
from django.db.models import Q

from catalog.models import Asana, Video
from live.models import LiveClass

User = settings.AUTH_USER_MODEL


class FavoriteVideo(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorite_videos")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "video"], name="uq_favorite_video")]


class FavoriteAsana(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorite_asanas")
    asana = models.ForeignKey(Asana, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "asana"], name="uq_favorite_asana")]


class VideoProgress(models.Model):
    """Where the member stopped watching. Powers "Continue watching"."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="video_progress")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name="progress")
    seconds_watched = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "video"], name="uq_video_progress")]
        verbose_name_plural = "video progress"


class PracticeLog(models.Model):
    """
    One row per practice. Total minutes, the streak and the weekly bar chart are
    all calculated from this table, so those numbers are never stored twice.
    """

    class Kind(models.TextChoices):
        VIDEO = "video", "Video"
        ASANA = "asana", "Asana"
        LIVE = "live_class", "Live class"
        BREATHING = "breathing", "Breathing"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="practice_logs")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    # Real links (not a loose id), so the database keeps them valid.
    video = models.ForeignKey(Video, on_delete=models.SET_NULL, null=True, blank=True)
    asana = models.ForeignKey(Asana, on_delete=models.SET_NULL, null=True, blank=True)
    live_class = models.ForeignKey(LiveClass, on_delete=models.SET_NULL, null=True, blank=True)
    minutes = models.PositiveSmallIntegerField()
    practiced_on = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-practiced_on", "-created_at"]
        indexes = [models.Index(fields=["user", "practiced_on"])]
        constraints = [
            # A video practice points at a video, an asana practice at an asana, and so on.
            models.CheckConstraint(
                name="ck_practice_matches_kind",
                condition=(
                    Q(kind="video", asana__isnull=True, live_class__isnull=True)
                    | Q(kind="asana", video__isnull=True, live_class__isnull=True)
                    | Q(kind="live_class", video__isnull=True, asana__isnull=True)
                    | Q(kind="breathing", video__isnull=True, asana__isnull=True, live_class__isnull=True)
                ),
            )
        ]


class Badge(models.Model):
    code = models.SlugField(max_length=40, unique=True)  # first_breath, streak_3, ...
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=190, blank=True)
    icon = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="earned_by")
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "badge"], name="uq_user_badge")]
