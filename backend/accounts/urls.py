from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/refresh/", views.RefreshView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/email-code/", views.SendEmailCodeView.as_view()),
    path("auth/verify-email/", views.VerifyEmailView.as_view()),
    path("auth/forgot-password/", views.ForgotPasswordView.as_view()),
    path("auth/reset-password/", views.ResetPasswordView.as_view()),
    path("me/", views.MeView.as_view()),
    path("me/delete/", views.DeleteAccountView.as_view()),
    path("me/settings/", views.MeSettingsView.as_view()),
]
