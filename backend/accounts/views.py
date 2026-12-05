import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.shortcuts import render
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from activity.services import mark_present

from . import verification
from .erase import erase_member
from .emails import send_password_reset_email
from .serializers import (
    ForgotPasswordSerializer, LoginSerializer, LogoutSerializer, RegisterSerializer,
    ResetPasswordSerializer, SettingsSerializer, UpdateMeSerializer, UserSerializer, tokens_for,
)
from .models import UserSettings

User = get_user_model()
log = logging.getLogger(__name__)


class AuthThrottleMixin:
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class RegisterView(AuthThrottleMixin, APIView):
    """POST /auth/register/  ->  creates the account and signs the member in."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        try:
            verification.send_code(user)
        except Exception:  # sign-up still works; the member can ask for the code again
            log.exception("Could not send the verification code")
        data = tokens_for(user)
        data["user"] = UserSerializer(user, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)


class LoginView(AuthThrottleMixin, TokenObtainPairView):
    """POST /auth/login/  {email, password}  ->  access, refresh, user."""
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            user = User.objects.filter(email__iexact=str(request.data.get("email", "")).strip()).first()
            if user:
                mark_present(user)
        return response


class RefreshView(AuthThrottleMixin, TokenRefreshView):
    """POST /auth/refresh/  {refresh}  ->  new access and refresh."""
    permission_classes = [AllowAny]


class LogoutView(APIView):
    """POST /auth/logout/  {refresh}  ->  cancels the refresh token."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            RefreshToken(serializer.validated_data["refresh"]).blacklist()
        except TokenError:
            return Response({"detail": "That refresh token is invalid or already used."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "Logged out."})


class MeView(generics.RetrieveUpdateAPIView):
    """GET /me/ shows the profile and plan. PUT or PATCH /me/ edits name, email and phone."""
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        mark_present(request.user)
        return super().retrieve(request, *args, **kwargs)

    def get_serializer_class(self):
        return UserSerializer if self.request.method == "GET" else UpdateMeSerializer

    def update(self, request, *args, **kwargs):
        serializer = UpdateMeSerializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        old_email = self.get_object().email
        user = serializer.save()
        if user.email != old_email:  # a new address has to be proven again
            user.email_verified = False
            user.save(update_fields=["email_verified"])
            try:
                verification.send_code(user, skip_wait=True)
            except Exception:
                log.exception("Could not send the verification code")
        return Response(UserSerializer(user, context={"request": request}).data)


class DeleteAccountView(APIView):
    """
    POST /me/delete/  {password}  ->  deletes the member's account.
    Their personal data is removed. If they ever had a plan, the empty account row stays (with no name or
    email) so that payment records can be kept for tax, as the Privacy Policy says.
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        user = request.user
        if user.is_staff:
            return Response({"error": "staff_account", "message": "Admin accounts are removed from the admin panel."},
                            status=status.HTTP_403_FORBIDDEN)
        if not user.check_password(str(request.data.get("password", ""))):
            return Response({"error": "wrong_password", "message": "That password is not right."}, status=status.HTTP_400_BAD_REQUEST)
        erase_member(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SendEmailCodeView(APIView):
    """POST /auth/email-code/  ->  emails a new 6-digit code (at most one a minute)."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.email_verified:
            return Response({"detail": "Your email is already verified.", "user": UserSerializer(request.user, context={"request": request}).data})
        try:
            verification.send_code(request.user)
        except verification.TooSoon as soon:
            return Response({"error": "too_soon", "message": f"Please wait {soon.wait} seconds before asking for another code.", "wait": soon.wait},
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
        except Exception:
            log.exception("Could not send the verification code")
            return Response({"error": "email_failed", "message": "We could not send the email. Please try again in a moment."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"detail": f"We sent a 6-digit code to {request.user.email}."})


class VerifyEmailView(APIView):
    """POST /auth/verify-email/  {code}  ->  marks the email verified and returns the member."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        code = str(request.data.get("code", ""))
        if not request.user.email_verified and not verification.check_code(request.user, code):
            return Response({"error": "wrong_code", "message": "That code is wrong or has expired. Check it, or ask for a new one."},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response({"user": UserSerializer(request.user, context={"request": request}).data})


class MeSettingsView(generics.RetrieveUpdateAPIView):
    """GET, PUT or PATCH /me/settings/  ->  the reminder switches on the Profile screen."""
    permission_classes = [IsAuthenticated]
    serializer_class = SettingsSerializer

    def get_object(self):
        settings_row, _ = UserSettings.objects.get_or_create(user=self.request.user)
        return settings_row

    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True  # PUT works like PATCH: send only what changed
        return super().update(request, *args, **kwargs)


class ForgotPasswordView(AuthThrottleMixin, APIView):
    """
    POST /auth/forgot-password/  {email}
    Always answers the same way, so nobody can use it to find out who has an account.
    """
    permission_classes = [AllowAny]
    message = "If an account exists for this email, a reset link is on its way."

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=serializer.validated_data["email"], is_active=True).first()
        if user:
            try:
                send_password_reset_email(user)
            except Exception:  # email problems must not reveal anything to the caller
                log.exception("Could not send the password reset email")
        return Response({"detail": self.message})


class ResetPasswordView(AuthThrottleMixin, APIView):
    """POST /auth/reset-password/  {uid, token, password}"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Your password has been changed. You can now sign in."})


def reset_password_page(request):
    """The page the email link opens: button to open the app, plus a form to set the password on the web."""
    return render(request, "accounts/reset_password.html", {
        "uid": request.GET.get("uid", ""),
        "token": request.GET.get("token", ""),
        "app_link": f"{settings.APP_DEEP_LINK}?uid={request.GET.get('uid', '')}&token={request.GET.get('token', '')}",
    })
