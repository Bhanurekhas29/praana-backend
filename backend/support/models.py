from django.conf import settings
from django.db import models


class Faq(models.Model):
    """A question and answer shown on the Help & support screen. Edited in the admin."""
    question = models.CharField(max_length=200)
    answer = models.TextField()
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class SupportRequest(models.Model):
    """A message a member sent from the app. Staff answer it in the admin and the member sees the reply."""

    class Topic(models.TextChoices):
        ACCOUNT = "account", "My account"
        PAYMENT = "payment", "Payments and plans"
        CONTENT = "content", "Videos, poses or classes"
        BUG = "bug", "Something is not working"
        OTHER = "other", "Something else"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ANSWERED = "answered", "Answered"
        CLOSED = "closed", "Closed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="support_requests")
    topic = models.CharField(max_length=10, choices=Topic.choices, default=Topic.OTHER)
    message = models.TextField(max_length=2000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    reply = models.TextField(blank=True, help_text="Your answer. The member sees it in the app.")
    replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def reference(self):
        return f"PRA-{self.pk:05d}"

    def __str__(self):
        return f"{self.reference} ({self.get_topic_display()})"
