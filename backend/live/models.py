from datetime import timedelta

from django.db import models
from django.utils import timezone

from catalog.models import Instructor
from core.models import Access, Level, TimeStamped


class LiveClass(TimeStamped):
    """A Zoom class. The app only opens zoom_url; nothing else happens in the app."""
    title = models.CharField(max_length=190)
    instructor = models.ForeignKey(Instructor, on_delete=models.SET_NULL, null=True, blank=True, related_name="live_classes")
    level = models.CharField(max_length=15, choices=Level.choices, default=Level.BEGINNER)
    starts_at = models.DateTimeField()  # stored in UTC, shown in IST
    duration_min = models.PositiveSmallIntegerField(default=45)
    zoom_url = models.URLField(max_length=500)
    access = models.CharField(max_length=4, choices=Access.choices, default=Access.FREE)
    is_cancelled = models.BooleanField(default=False)

    class Meta:
        ordering = ["starts_at"]
        indexes = [models.Index(fields=["starts_at"])]
        verbose_name_plural = "live classes"

    def __str__(self):
        return f"{self.title} ({self.starts_at:%d %b %H:%M})"

    @property
    def ends_at(self):
        return self.starts_at + timedelta(minutes=self.duration_min)

    @property
    def status(self):
        """Never stored, so it can never be wrong: cancelled, upcoming, live or completed."""
        if self.is_cancelled:
            return "cancelled"
        now = timezone.now()
        if now < self.starts_at:
            return "upcoming"
        if now <= self.ends_at:
            return "live"
        return "completed"
