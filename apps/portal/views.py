"""Temporary Bootstrap 5 portal views wired directly to backend domain services."""

import logging
from smtplib import SMTPException

from allauth.socialaccount.models import SocialApp
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.accounts.services import (
    _UNSET,
    authenticate_credentials,
    change_user_password,
    confirm_password_reset,
    get_or_create_user_profile,
    needs_profile_completion,
    register_user,
    resend_verification_email,
    send_password_reset_email,
    update_user_profile,
    verify_email_token,
)
from apps.explanations.services import (
    get_explanation_for_profession,
    get_explanation_for_user,
    get_user_profession,
)
from apps.professions.models import Profession
from apps.reactions.services import toggle_fire_reaction
from apps.updates.services import (
    get_personalized_updates_queryset,
    get_published_categories,
    get_published_update_detail,
    get_published_updates_queryset,
)

from .decorators import verified_login_required
from .forms import (
    PasswordResetRequestForm,
    PortalLoginForm,
    PortalPasswordChangeForm,
    PortalPasswordResetConfirmForm,
    PortalRegisterForm,
    ProfileCompletionForm,
    ProfileUpdateForm,
    ResendVerificationForm,
)

logger = logging.getLogger(__name__)


def _is_google_oauth_configured() -> bool:
    if getattr(settings, "GOOGLE_CLIENT_ID", "") and getattr(
        settings, "GOOGLE_CLIENT_SECRET", ""
    ):
        return True
    return SocialApp.objects.filter(provider="google").exists()


def _safe_next_url(request, fallback: str) -> str:
    candidate = request.POST.get("next") or request.GET.get("next") or ""
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}
    ):
        return candidate
    return fallback


def landing_view(request):
    """Public landing page introducing Mr.CODE Portal with inline auth modal cards."""
    if request.user.is_authenticated and request.user.is_email_verified:
        return redirect("portal:dashboard")
    professions = Profession.objects.filter(is_active=True).order_by(
        "display_order", "name"
    )
    return render(
        request,
        "landing/home.html",
        {
            "professions": professions,
            "login_form": PortalLoginForm(auto_id="login_%s"),
            "register_form": PortalRegisterForm(auto_id="reg_%s"),
            "google_oauth_configured": _is_google_oauth_configured(),
        },
    )


def register_view(request):
    """Traditional registration page with optional Google Sign-In."""
    if request.user.is_authenticated and request.user.is_email_verified:
        return redirect("portal:dashboard")

    if request.method == "POST":
        form = PortalRegisterForm(request.POST)
        if form.is_valid():
            try:
                user = register_user(
                    username=form.cleaned_data["username"],
                    email=form.cleaned_data["email"],
                    password=form.cleaned_data["password"],
                    profession=form.cleaned_data.get("profession"),
                    request=request,
                )
            except (SMTPException, OSError):
                logger.exception("SMTP failure while sending registration verification email.")
                messages.error(
                    request,
                    "Unable to send the verification email due to an SMTP configuration or connection error. Please check your email settings and try again.",
                )
            else:
                request.session["pending_verification_email"] = user.email
                messages.success(
                    request,
                    "Account created! Please check your email for the verification link.",
                )
                return redirect("portal:verification-pending")
    else:
        form = PortalRegisterForm()

    return render(
        request,
        "accounts/register.html",
        {
            "form": form,
            "google_oauth_configured": _is_google_oauth_configured(),
        },
    )


def login_view(request):
    """Login page supporting username/email + password and Google Sign-In."""
    if request.user.is_authenticated and request.user.is_email_verified:
        if needs_profile_completion(request.user):
            return redirect("portal:profile-complete")
        return redirect("portal:dashboard")

    oauth_error = request.GET.get("error")
    if oauth_error == "account_exists_email":
        messages.error(
            request,
            (
                "An account with this email already exists. For your security, "
                "please sign in with your password instead of automatic Google linking."
            ),
        )

    if request.method == "POST":
        form = PortalLoginForm(request.POST)
        if form.is_valid():
            user, error_message, error_code = authenticate_credentials(
                identifier=form.cleaned_data["identifier"],
                password=form.cleaned_data["password"],
                request=request,
            )
            if error_code == "email_not_verified":
                request.session["pending_verification_email"] = user.email
                messages.warning(request, error_message)
                return redirect("portal:verification-pending")
            if error_code:
                messages.error(request, error_message)
            else:
                auth_login(
                    request,
                    user,
                    backend="apps.accounts.backends.UsernameOrEmailBackend",
                )
                if form.cleaned_data.get("remember_me"):
                    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
                else:
                    request.session.set_expiry(0)
                if needs_profile_completion(user):
                    return redirect("portal:profile-complete")
                return redirect(_safe_next_url(request, "/dashboard/"))
    else:
        form = PortalLoginForm()

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "google_oauth_configured": _is_google_oauth_configured(),
            "next": request.GET.get("next", ""),
        },
    )


@require_POST
def logout_view(request):
    """Log out the current session user safely via POST."""
    auth_logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("portal:landing")


def verification_pending_view(request):
    """Inform user that email verification is required and allow resending link."""
    initial_email = request.session.get("pending_verification_email", "")
    if request.method == "POST":
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            try:
                message = resend_verification_email(
                    email=form.cleaned_data["email"], request=request
                )
            except (SMTPException, OSError):
                logger.exception("SMTP failure while resending verification email.")
                messages.error(
                    request,
                    "Unable to send verification email right now. Please check SMTP settings and try again.",
                )
            else:
                request.session["pending_verification_email"] = form.cleaned_data["email"]
                messages.info(request, message)
            return redirect("portal:verification-pending")
    else:
        form = ResendVerificationForm(initial={"email": initial_email})

    return render(
        request,
        "accounts/verify_email.html",
        {"form": form, "pending_email": initial_email},
    )


def verify_email_result_view(request, uidb64: str, token: str):
    """Verify email token from emailed link and render success or failure result."""
    success, message, user = verify_email_token(uidb64=uidb64, token=token)
    if success:
        request.session.pop("pending_verification_email", None)
    return render(
        request,
        "accounts/verification_result.html",
        {
            "success": success,
            "result_message": message,
            "verified_user": user,
        },
    )


def password_reset_request_view(request):
    """Forgot password page sending password reset email."""
    if request.method == "POST":
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            try:
                message = send_password_reset_email(
                    email=form.cleaned_data["email"], request=request
                )
            except (SMTPException, OSError):
                logger.exception("SMTP failure while sending password reset email.")
                messages.error(
                    request,
                    "Unable to send password reset email right now. Please check SMTP settings and try again.",
                )
            else:
                messages.success(request, message)
            return redirect("portal:password-reset")
    else:
        form = PasswordResetRequestForm()
    return render(request, "accounts/forgot_password.html", {"form": form})


def password_reset_confirm_view(request, uidb64: str, token: str):
    """Password reset confirmation page setting a new password."""
    if request.method == "POST":
        form = PortalPasswordResetConfirmForm(request.POST)
        if form.is_valid():
            try:
                success, message = confirm_password_reset(
                    uidb64=uidb64,
                    token=token,
                    new_password=form.cleaned_data["new_password"],
                )
            except DjangoValidationError as exc:
                for msg in exc.messages:
                    form.add_error("new_password", msg)
            else:
                if success:
                    return redirect("portal:password-reset-done")
                messages.error(request, message)
    else:
        form = PortalPasswordResetConfirmForm()

    return render(
        request,
        "accounts/reset_password.html",
        {"form": form, "uidb64": uidb64, "token": token},
    )


def password_reset_done_view(request):
    """Dedicated password reset success page."""
    return render(request, "accounts/reset_password_done.html")


@verified_login_required
def profile_completion_view(request):
    """Onboarding page to collect full name, profession, and areas of interest."""
    profile = get_or_create_user_profile(request.user)
    if request.method == "POST":
        form = ProfileCompletionForm(request.POST)
        if form.is_valid():
            update_user_profile(
                request.user,
                full_name=form.cleaned_data["full_name"],
                profession=form.cleaned_data["profession"],
                interests=form.cleaned_data.get("interests", ""),
            )
            messages.success(request, "Profile completed! Welcome to your personalized feed.")
            return redirect("portal:dashboard")
    else:
        form = ProfileCompletionForm(
            initial={
                "full_name": profile.full_name,
                "profession": profile.profession,
                "interests": ", ".join(i.name for i in profile.interests.all()),
            }
        )

    professions = Profession.objects.filter(is_active=True).order_by(
        "display_order", "name"
    )
    suggested_topics = [
        "Artificial Intelligence",
        "Cloud & DevOps",
        "Cybersecurity",
        "Healthcare Tech",
        "EdTech",
        "Business Automation",
    ]
    return render(
        request,
        "profiles/onboarding.html",
        {
            "form": form,
            "profile": profile,
            "professions": professions,
            "suggested_topics": suggested_topics,
        },
    )


def _time_of_day_greeting() -> str:
    hour = timezone.localtime().hour
    if 5 <= hour < 12:
        return "Good morning"
    if 12 <= hour < 17:
        return "Good afternoon"
    return "Good evening"


def _build_feed_entries(updates, profession) -> list[dict]:
    return [
        {
            "update": item,
            "explanation": get_explanation_for_profession(item, profession),
        }
        for item in updates
    ]


@verified_login_required
def dashboard_view(request):
    """Personalized technology intelligence dashboard."""
    if needs_profile_completion(request.user):
        return redirect("portal:profile-complete")

    profile = get_or_create_user_profile(request.user)
    profession = get_user_profession(request.user)
    category = request.GET.get("category", "").strip()
    search = request.GET.get("search", "").strip()
    only_with_explanation = request.GET.get("only_with_explanation") == "1"

    queryset = get_personalized_updates_queryset(
        user=request.user,
        category=category or None,
        search=search or None,
        only_with_explanation=only_with_explanation,
    )

    page_number = request.GET.get("page") or "1"
    featured_item = None
    feed_queryset = queryset
    if (
        not category
        and not search
        and not only_with_explanation
        and str(page_number) == "1"
    ):
        featured_obj = queryset.first()
        if featured_obj is not None:
            featured_item = {
                "update": featured_obj,
                "explanation": get_explanation_for_profession(featured_obj, profession),
            }
            feed_queryset = queryset.exclude(pk=featured_obj.pk)

    paginator = Paginator(feed_queryset, 6)
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "dashboard/dashboard.html",
        {
            "greeting": _time_of_day_greeting(),
            "profile": profile,
            "profession": profession,
            "interests": [i.name for i in profile.interests.all()],
            "featured_item": featured_item,
            "feed_items": _build_feed_entries(page_obj.object_list, profession),
            "page_obj": page_obj,
            "categories": get_published_categories(),
            "selected_category": category,
            "search_query": search,
            "only_with_explanation": only_with_explanation,
        },
    )


@verified_login_required
def update_list_view(request):
    """Browse and search all published technology updates."""
    if needs_profile_completion(request.user):
        return redirect("portal:profile-complete")

    profile = get_or_create_user_profile(request.user)
    profession = get_user_profession(request.user)
    category = request.GET.get("category", "").strip()
    search = request.GET.get("search", "").strip()

    queryset = get_published_updates_queryset(
        category=category or None,
        search=search or None,
        user=request.user,
    )
    paginator = Paginator(queryset, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "updates/update_list.html",
        {
            "profile": profile,
            "profession": profession,
            "feed_items": _build_feed_entries(page_obj.object_list, profession),
            "page_obj": page_obj,
            "categories": get_published_categories(),
            "selected_category": category,
            "search_query": search,
        },
    )


@verified_login_required
def update_detail_view(request, pk: int):
    """Display original technology update, general AI summary, and profession explanation."""
    if needs_profile_completion(request.user):
        return redirect("portal:profile-complete")

    update = get_published_update_detail(update_id=pk, user=request.user)
    profession = get_user_profession(request.user)
    explanation = get_explanation_for_user(update, request.user)
    return render(
        request,
        "updates/update_detail.html",
        {
            "update": update,
            "profession": profession,
            "explanation": explanation,
        },
    )


@verified_login_required
@require_POST
def toggle_reaction_view(request, pk: int):
    """Toggle Fire reaction on a published update and redirect back."""
    is_reacted, fire_count = toggle_fire_reaction(user=request.user, update_id=pk)
    action_text = "Added Fire reaction" if is_reacted else "Removed Fire reaction"
    messages.success(request, f"{action_text} (Total: {fire_count}).")
    return redirect(_safe_next_url(request, f"/updates/{pk}/"))


@verified_login_required
def profile_view(request):
    """Display the authenticated user's profile overview."""
    profile = get_or_create_user_profile(request.user)
    return render(
        request,
        "profiles/profile.html",
        {
            "profile": profile,
            "interests": [i.name for i in profile.interests.all()],
        },
    )


@verified_login_required
def profile_edit_view(request):
    """Edit profile details, profession, interests, avatar, and password settings."""
    profile = get_or_create_user_profile(request.user)
    profile_form = ProfileUpdateForm(
        initial={
            "full_name": profile.full_name,
            "profession": profile.profession,
            "interests": ", ".join(i.name for i in profile.interests.all()),
        }
    )
    password_form = PortalPasswordChangeForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            profile_form = ProfileUpdateForm(request.POST, request.FILES)
            if profile_form.is_valid():
                update_user_profile(
                    request.user,
                    full_name=profile_form.cleaned_data.get("full_name", ""),
                    profession=profile_form.cleaned_data.get("profession"),
                    interests=profile_form.cleaned_data.get("interests", ""),
                    profile_picture=profile_form.cleaned_data.get("profile_picture")
                    or _UNSET,
                    remove_profile_picture=profile_form.cleaned_data.get(
                        "remove_profile_picture", False
                    ),
                )
                messages.success(request, "Profile updated successfully.")
                return redirect("portal:profile")
        elif action == "change_password":
            password_form = PortalPasswordChangeForm(request.POST)
            if password_form.is_valid():
                try:
                    change_user_password(
                        user=request.user,
                        current_password=password_form.cleaned_data["current_password"],
                        new_password=password_form.cleaned_data["new_password"],
                    )
                except DjangoValidationError as exc:
                    for msg in exc.messages:
                        password_form.add_error(None, msg)
                else:
                    # Keep session authenticated after password change
                    auth_login(
                        request,
                        request.user,
                        backend="apps.accounts.backends.UsernameOrEmailBackend",
                    )
                    messages.success(request, "Password changed successfully.")
                    return redirect("portal:profile-edit")

    return render(
        request,
        "profiles/edit_profile.html",
        {
            "profile": profile,
            "interests": [i.name for i in profile.interests.all()],
            "profile_form": profile_form,
            "password_form": password_form,
        },
    )
