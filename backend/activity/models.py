"""What each member does in the app: favourites, watch progress, practice, badges."""
from django.conf import settings
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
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


class DailyAttendance(models.Model):
    """
    One row per member per day, made when the member signs in or opens the app (source "login"),
    or when an admin marks the day by hand (source "admin"). A past day with no row counts as absent.
    """

    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"

    class Source(models.TextChoices):
        LOGIN = "login", "Member signed in"
        ADMIN = "admin", "Marked by admin"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="attendance")
    day = models.DateField()
    status = models.CharField(max_length=7, choices=Status.choices, default=Status.PRESENT)
    source = models.CharField(max_length=5, choices=Source.choices, default=Source.LOGIN)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-day", "user"]
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="uq_attendance_user_day")]
        verbose_name_plural = "daily attendance"

    def __str__(self):
        return f"{self.user} {self.day} {self.status}"


class ClassAbsence(models.Model):
    """
    Zoom class attendance only stores the exceptions: everyone is present unless an admin
    adds the member here.
    """
    live_class = models.ForeignKey(LiveClass, on_delete=models.CASCADE, related_name="absences")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="class_absences")
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["live_class", "user"], name="uq_class_absence")]

    def __str__(self):
        return f"{self.user} absent from {self.live_class}"


class OutreachLog(models.Model):
    """A record of each batch of "we miss you" emails an admin sent, so nobody is emailed twice by accident."""
    sent_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="outreach_sent")
    audience = models.CharField(max_length=120)
    subject = models.CharField(max_length=190)
    message = models.TextField()
    sent = models.PositiveIntegerField(default=0)
    failed = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} ({self.sent} sent)"


class EmailSettings(models.Model):
    """
    The admin's control panel for emails to members. There is only ever one row.
      bulk_enabled      master switch for the manual "Send email" page (off = nothing can be sent in bulk)
      recurring_*       an automatic email to FREE members to encourage them to go Pro, on the admin's schedule
    """
    bulk_enabled = models.BooleanField("Allow bulk emails", default=False,
                                       help_text="Off by default. While off, the Send email page cannot send to a group (a test to yourself still works).")

    recurring_enabled = models.BooleanField("Send the recurring email", default=False,
                                            help_text="Sends automatically to free members only, to encourage them to go Pro.")
    recurring_subject = models.CharField("Subject", max_length=190, default="Unlock all of Praana with Pro")
    recurring_message = models.TextField("Message", default=(
        "Hi {name},\n\n"
        "You have been enjoying Praana on the free plan. With Pro you get every class, video and asana, "
        "plus live Zoom sessions with our teachers.\n\n"
        "Open the app and tap Plans to go Pro whenever you are ready.\n\n"
        "With care,\nTeam Praana"))
    recurring_every_days = models.PositiveSmallIntegerField("Repeat every (days)", default=7,
                                                            validators=[MinValueValidator(1), MaxValueValidator(90)],
                                                            help_text="1 = every day, 7 = every week, 30 = about once a month.")
    recurring_weekday = models.PositiveSmallIntegerField("On this weekday", null=True, blank=True,
                                                         validators=[MaxValueValidator(6)],
                                                         help_text="0 = Monday ... 6 = Sunday. Only used when repeating every 7, 14 or 30 days is a whole number of weeks; leave empty for any day.")
    recurring_time = models.TimeField("Send at (Indian time)", default="10:00")
    recurring_next_at = models.DateTimeField("Next send", null=True, blank=True, editable=False)
    recurring_last_at = models.DateTimeField("Last sent", null=True, blank=True, editable=False)
    # --- automatic "here is your Zoom link" email before each live class
    class_reminder_enabled = models.BooleanField("Email the Zoom link automatically", default=False,
                                                 help_text="Sends each live class's link once, shortly before it starts, to the members allowed in.")
    class_reminder_minutes = models.PositiveIntegerField("Send this long before the class (minutes)", default=30,
                                                         validators=[MinValueValidator(5), MaxValueValidator(10080)])
    class_reminder_last_run_at = models.DateTimeField("Scheduler last checked", null=True, blank=True, editable=False)
    # --- how emails are sent (leave off to use the server's own email service)
    class Security(models.TextChoices):
        STARTTLS = "starttls", "TLS (STARTTLS), usually port 587"
        SSL = "ssl", "SSL, usually port 465"

    smtp_enabled = models.BooleanField("Send all emails through my SMTP account", default=False,
                                       help_text="Off = the server's own email service is used. Turn on after saving your Gmail details and testing the connection.")
    smtp_host = models.CharField("SMTP server", max_length=190, default="smtp.gmail.com")
    smtp_port = models.PositiveIntegerField("Port", default=587, validators=[MinValueValidator(1), MaxValueValidator(65535)])
    smtp_security = models.CharField("Security", max_length=8, choices=Security.choices, default=Security.STARTTLS)
    smtp_username = models.EmailField("Gmail address (username)", blank=True)
    smtp_from_name = models.CharField("Sender name", max_length=80, default="Praana")
    smtp_password_encrypted = models.TextField(blank=True, editable=False)  # the app password, encrypted; never shown again
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "email settings"
        verbose_name_plural = "email settings"

    def __str__(self):
        return "Email settings"

    @classmethod
    def load(cls):
        row, _ = cls.objects.get_or_create(pk=1)
        return row

    # --- the SMTP password is only ever stored encrypted
    @property
    def smtp_password(self):
        from core.crypto import decrypt
        return decrypt(self.smtp_password_encrypted)

    def set_smtp_password(self, plain):
        from core.crypto import encrypt
        self.smtp_password_encrypted = encrypt(plain) if plain else ""

    @property
    def smtp_ready(self):
        """Switched on and complete enough to use (the password also has to decrypt with the current key)."""
        return bool(self.smtp_enabled and self.smtp_host and self.smtp_username and self.smtp_password)

    def schedule_next(self, now=None, after_run=False):
        """
        Work out the next send. Turning it on (or changing the time) picks the next time the clock
        reaches the send time, so nothing fires the moment you flip the switch. After a run it is
        'every N days' from the day of that run.
        """
        from datetime import datetime, timedelta

        from django.utils import timezone

        if not self.recurring_enabled:
            self.recurring_next_at = None
            return
        now = now or timezone.now()
        local = timezone.localtime(now)
        at = self.recurring_time
        if isinstance(at, str):
            at = datetime.strptime(at, "%H:%M" if len(at) == 5 else "%H:%M:%S").time()
        if after_run:
            day = local.date() + timedelta(days=self.recurring_every_days)
        else:
            day = local.date() if datetime.combine(local.date(), at) > local.replace(tzinfo=None) else local.date() + timedelta(days=1)
        if self.recurring_weekday is not None and self.recurring_every_days % 7 == 0:
            day += timedelta(days=(self.recurring_weekday - day.weekday()) % 7)  # move forward to the chosen weekday
        self.recurring_next_at = timezone.make_aware(datetime.combine(day, at))

    @property
    def recurring_due(self):
        from django.utils import timezone
        return bool(self.recurring_enabled and self.recurring_next_at and timezone.now() >= self.recurring_next_at)
