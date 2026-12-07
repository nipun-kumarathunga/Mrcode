"""URL routes for the temporary Bootstrap 5 testing interface."""

from django.urls import path

from .views import (
    dashboard_view,
    landing_view,
    login_view,
    logout_view,
    password_reset_confirm_view,
    password_reset_done_view,
    password_reset_request_view,
    profile_completion_view,
    profile_edit_view,
    profile_view,
    register_view,
    toggle_reaction_view,
    update_detail_view,
    update_list_view,
    verification_pending_view,
    verify_email_result_view,
)

app_name = "portal"

urlpatterns = [
    path("", landing_view, name="landing"),
    path("auth/register/", register_view, name="register"),
    path("auth/login/", login_view, name="login"),
    path("auth/logout/", logout_view, name="logout"),
    path(
        "auth/verification-pending/",
        verification_pending_view,
        name="verification-pending",
    ),
    path(
        "auth/verify-email/<str:uidb64>/<str:token>/",
        verify_email_result_view,
        name="verify-email-result",
    ),
    path(
        "auth/password-reset/",
        password_reset_request_view,
        name="password-reset",
    ),
    path(
        "auth/password-reset/confirm/<str:uidb64>/<str:token>/",
        password_reset_confirm_view,
        name="password-reset-confirm",
    ),
    path(
        "auth/password-reset/done/",
        password_reset_done_view,
        name="password-reset-done",
    ),
    path("profile/complete/", profile_completion_view, name="profile-complete"),
    path("profile/", profile_view, name="profile"),
    path("profile/edit/", profile_edit_view, name="profile-edit"),
    path("dashboard/", dashboard_view, name="dashboard"),
    path("updates/", update_list_view, name="update-list"),
    path("updates/<int:pk>/", update_detail_view, name="update-detail"),
    path("updates/<int:pk>/react/", toggle_reaction_view, name="update-react"),
]
