"""URL routes for professions API."""

from django.urls import path

from .views import ProfessionListView

app_name = "professions_api"

urlpatterns = [
    path("", ProfessionListView.as_view(), name="profession-list"),
]
