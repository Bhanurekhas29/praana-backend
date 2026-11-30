from urllib.parse import urlparse

from django.db import models

from core.models import Access, Level, TimeStamped


class Instructor(TimeStamped):
    name = models.CharField(max_length=120)
    title = models.CharField(max_length=120, blank=True)  # e.g. "Senior instructor"
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="instructors/", blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# ------------------------------------------------------------------ asanas
class AsanaCategory(models.Model):
    name = models.CharField(max_length=60, unique=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "asana categories"

    def __str__(self):
        return self.name


class Benefit(models.Model):
    """Each benefit is stored once ("Focus", "Hip opening") and shared by many asanas."""
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Asana(TimeStamped):
    name = models.CharField(max_length=120, unique=True)
    sanskrit_name = models.CharField(max_length=160, blank=True)
    category = models.ForeignKey(AsanaCategory, on_delete=models.PROTECT, related_name="asanas")
    level = models.CharField(max_length=15, choices=Level.choices, default=Level.BEGINNER)
    duration_min = models.PositiveSmallIntegerField(default=2)  # shown as "2 min"
    benefits = models.ManyToManyField(Benefit, blank=True, related_name="asanas")
    safety_tip = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to="asanas/", blank=True)  # outline picture for the library card
    access = models.CharField(max_length=4, choices=Access.choices, default=Access.FREE)
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]
        indexes = [models.Index(fields=["is_published", "sort_order"])]

    def __str__(self):
        return self.name


class AsanaStep(models.Model):
    asana = models.ForeignKey(Asana, on_delete=models.CASCADE, related_name="steps")
    step_no = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=160)
    instruction = models.TextField()
    breathing_cue = models.CharField(max_length=160, blank=True)
    image = models.ImageField(upload_to="asana-steps/", blank=True)  # outline picture for this step

    class Meta:
        ordering = ["asana", "step_no"]
        constraints = [models.UniqueConstraint(fields=["asana", "step_no"], name="uq_asana_step_no")]

    def __str__(self):
        return f"{self.asana} / step {self.step_no}"


# ------------------------------------------------------------------ videos
class VideoCategory(models.Model):
    name = models.CharField(max_length=60, unique=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "video categories"

    def __str__(self):
        return self.name


class Video(TimeStamped):
    title = models.CharField(max_length=190)
    description = models.TextField(blank=True)
    category = models.ForeignKey(VideoCategory, on_delete=models.PROTECT, related_name="videos")
    instructor = models.ForeignKey(Instructor, on_delete=models.SET_NULL, null=True, blank=True, related_name="videos")
    level = models.CharField(max_length=15, choices=Level.choices, default=Level.BEGINNER)
    duration_seconds = models.PositiveIntegerField(default=0)
    video_url = models.URLField(max_length=500)  # YouTube / Vimeo / Bunny link pasted by the admin
    thumbnail = models.ImageField(upload_to="videos/", blank=True)
    access = models.CharField(max_length=4, choices=Access.choices, default=Access.FREE)
    is_featured = models.BooleanField(default=False)
    view_count = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["is_published", "-created_at"])]

    def __str__(self):
        return self.title

    @property
    def provider(self):
        """Worked out from the link's host, so it is never stored twice."""
        host = (urlparse(self.video_url).hostname or "").lower()

        def on(*domains):  # youtube.com and www.youtube.com match; notyoutube.com does not
            return any(host == d or host.endswith("." + d) for d in domains)

        if on("youtube.com", "youtu.be", "youtube-nocookie.com"):
            return "youtube"
        if on("vimeo.com"):
            return "vimeo"
        if on("mediadelivery.net", "bunnycdn.com", "b-cdn.net", "bunny.net"):
            return "bunny"
        return "other"
