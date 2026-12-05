from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    code = models.SlugField(max_length=30, unique=True)  # monthly, quarterly, yearly
    name = models.CharField(max_length=60)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    duration_days = models.PositiveSmallIntegerField()
    trial_days = models.PositiveSmallIntegerField(default=7)
    is_best_value = models.BooleanField(default=False)  # shows the BEST VALUE ribbon
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order"]

    def __str__(self):
        return self.name


class Subscription(models.Model):
    """
    One row per plan a member has started.
    A member is Pro while current_period_end is in the future.
    The status (trialing, active, cancelled, expired) is worked out from the
    dates below, so it can never go out of date.
    """

    class Source(models.TextChoices):
        PAYMENT = "payment", "Payment"
        TRIAL = "trial", "Free trial"
        ADMIN = "admin", "Granted by admin"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.PAYMENT)
    started_at = models.DateTimeField(default=timezone.now)
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField()
    cancelled_at = models.DateTimeField(null=True, blank=True)  # cancelled = will not renew; access stays until period end
    provider_ref = models.CharField(max_length=120, blank=True)  # Cashfree order id
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["user", "current_period_end"])]

    def __str__(self):
        return f"{self.user} - {self.plan} ({self.status})"

    @property
    def status(self):
        now = timezone.now()
        if self.current_period_end <= now:
            return "expired"
        if self.cancelled_at:
            return "cancelled"
        if self.trial_ends_at and now < self.trial_ends_at:
            return "trialing"
        return "active"


class Payment(models.Model):
    """The member is reached through the subscription, so the user is not stored again here."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    provider = models.CharField(max_length=30, default="cashfree")
    provider_payment_id = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.amount} {self.currency} ({self.status})"


class PaymentOrder(models.Model):
    """
    One attempt to pay for a plan through Cashfree. The member only gets the plan once Cashfree says
    the order is paid (see plans/payments.py). Until then this row is all that exists.
    """

    class Status(models.TextChoices):
        CREATED = "created", "Waiting for payment"
        PAID = "paid", "Paid"
        EXPIRED = "expired", "Expired or cancelled"

    order_id = models.CharField(max_length=50, unique=True)  # also our secret link to the checkout page
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_orders")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="orders")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CREATED)
    session_id = models.TextField(blank=True)  # Cashfree payment_session_id, used by the checkout page
    cf_payment_id = models.CharField(max_length=60, blank=True)
    subscription = models.OneToOneField(Subscription, null=True, blank=True, on_delete=models.SET_NULL, related_name="order")
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_id} ({self.status})"
