"""Shared building blocks used by every other app. No tables are created here."""
from django.db import models


class Access(models.TextChoices):
    """Who may open an item. Pro items show a lock to Free members."""
    FREE = "free", "Free"
    PRO = "pro", "Pro"


class Level(models.TextChoices):
    """One level list for asanas, videos and live classes."""
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"
    ALL = "all", "All levels"


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
