"""Root URL configuration for Mr.CODE Portal."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import connections
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    """Lightweight health check confirming Django and database connectivity."""
    db_ok = True
    try:
        connections["default"].ensure_connection()
    except Exception:
        db_ok = False
    status_code = 200 if db_ok else 503
    return JsonResponse(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "mr-code-portal",
            "database": "connected" if db_ok else "unavailable",
        },
        status=status_code,
    )


from apps.accounts.views import ProfileView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("api/health/", health_check, name="api-health"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/profile/", ProfileView.as_view(), name="api-profile"),
    path("api/professions/", include("apps.professions.urls")),
    path("api/updates/", include("apps.updates.urls")),
    path("api/integrations/", include("apps.integrations.urls")),
    path("", include("apps.portal.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
