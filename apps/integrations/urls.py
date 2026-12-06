"""URL routes for external automation integrations."""

from django.urls import path

from .views import N8NUpdateIngestView

app_name = "integrations_api"

urlpatterns = [
    path("n8n/updates/", N8NUpdateIngestView.as_view(), name="n8n-update-ingest"),
]
