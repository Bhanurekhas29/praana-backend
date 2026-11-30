from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserSettings

User = get_user_model()


def email_in_use(email, exclude_pk=None):
    qs = User.objects.filter(email__iexact=email)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


class UserSerializer(serializers.ModelSerializer):
    """What the app shows on Profile: who the member is and whether they are Free or Pro."""

    avatar = serializers.ImageField(read_only=True)

    class Meta:
        model = User
        fields = ("id", "name", "email", "email_verified", "phone", "avatar", "date_joined")
        read_only_fields = fields

    def to_representation(self, user):
        data = super().to_representation(user)
        now = timezone.now()
        sub = user.subscriptions.filter(current_period_end__gt=now).order_by("-current_period_end").first()
        as_text = serializers.DateTimeField().to_representation
        trial_end = sub.trial_ends_at if sub and sub.trial_ends_at and sub.trial_ends_at > now else None
        data["plan"] = "pro" if sub else "free"
        data["pro_until"] = as_text(sub.current_period_end) if sub else None
        data["trial_ends_at"] = as_text(trial_end) if trial_end else None
        data["subscription_status"] = sub.status if sub else None
        return data


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Please enter your name.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if email_in_use(value):
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        # checked together so the password is not allowed to be too similar to the name or email
        candidate = User(name=attrs.get("name", ""), email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], user=candidate)
        except Exception as exc:  # django ValidationError -> list of messages
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        return attrs

    def create(self, validated):
        user = User.objects.create_user(
            email=validated["email"], password=validated["password"],
            name=validated["name"], phone=validated.get("phone", ""),
        )
        UserSettings.objects.create(user=user)
        return user


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class LoginSerializer(TokenObtainPairSerializer):
    """Email + password. Returns the tokens and the member's profile."""

    def validate(self, attrs):
        data = super().validate(attrs)  # raises 401 for a wrong password or a blocked member
        data["user"] = UserSerializer(self.user, context=self.context).data
        return data


class UpdateMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("name", "email", "phone")
        extra_kwargs = {"name": {"required": False}, "email": {"required": False}, "phone": {"required": False}}

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if email_in_use(value, exclude_pk=self.instance.pk):
            raise serializers.ValidationError("This email is already used by another account.")
        return value


class SettingsSerializer(serializers.ModelSerializer):
    daily_reminder_time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M", "%H:%M:%S"])

    class Meta:
        model = UserSettings
        fields = ("class_reminders", "daily_reminder", "daily_reminder_time")


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(attrs["uid"])), is_active=True)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            user = None
        if user is None or not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": "This reset link is invalid or has expired. Please ask for a new one."})
        try:
            validate_password(attrs["password"], user=user)
        except Exception as exc:
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        attrs["user"] = user
        return attrs

    def save(self):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["password"])
        user.save(update_fields=["password"])  # this also makes the used token stop working
        return user
