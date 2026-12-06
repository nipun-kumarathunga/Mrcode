"""Access-control decorators for the temporary portal UI."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme


def verified_login_required(view_func):
    """Require an authenticated AND email-verified user for protected portal pages."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            next_url = request.get_full_path()
            if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(f"/auth/login/?next={next_url}")
            return redirect("portal:login")

        if not getattr(request.user, "is_email_verified", False):
            request.session["pending_verification_email"] = request.user.email
            logout(request)
            messages.warning(
                request,
                "Please verify your email address before accessing protected portal pages.",
            )
            return redirect("portal:verification-pending")

        return view_func(request, *args, **kwargs)

    return _wrapped
