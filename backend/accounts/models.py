from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def get_by_natural_key(self, email):
        """Sign in by email without caring about capital letters (ASHA@x.com = asha@x.com)."""
        return self.get(email__iexact=email.strip())

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("email_verified", True)  # admins made on the command line are trusted
        return self.create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Members and admins share one table.
      is_staff  = can sign in to the admin panel
      is_active = False means the member is blocked
    Last sign-in time is the built-in `last_login` column.
    """
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    @property
    def is_pro(self):
        """Pro while any subscription (trial, paid, or admin-granted) has not ended."""
        return self.subscriptions.filter(current_period_end__gt=timezone.now()).exists()


class UserSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="settings")
    class_reminders = models.BooleanField(default=True)
    daily_reminder = models.BooleanField(default=False)
    daily_reminder_time = models.TimeField(default="07:00")
    promo_emails = models.BooleanField(default=True)  # False after the member clicks "unsubscribe" in an email

    class Meta:
        verbose_name_plural = "user settings"

    def __str__(self):
        return f"Settings for {self.user}"


class EmailCode(models.Model):
    """A 6-digit code emailed to a member to prove the address is theirs. Only a hash of the code is stored."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_codes")
    email = models.EmailField()          # the address the code was sent to
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now)
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Code for {self.email}"
