"""URL routes for authentication APIs."""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    GoogleOAuthConfigView,
    LoginView,
    LogoutView,
    MeView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    ResendVerificationEmailView,
    VerifyEmailView,
)

app_name = "accounts_api"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("email/verify/", VerifyEmailView.as_view(), name="verify-email"),
    path(
        "email/resend-verification/",
        ResendVerificationEmailView.as_view(),
        name="resend-verification",
    ),
    path("password/reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path(
        "password/reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("password/change/", PasswordChangeView.as_view(), name="password-change"),
    path("google/config/", GoogleOAuthConfigView.as_view(), name="google-config"),
]
