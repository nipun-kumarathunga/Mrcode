"""URL routes for technology updates API."""

from django.urls import path

from .views import (
    TechnologyUpdateCategoryListView,
    TechnologyUpdateDetailView,
    TechnologyUpdateListView,
)

app_name = "updates_api"

urlpatterns = [
    path("", TechnologyUpdateListView.as_view(), name="update-list"),
    path("categories/", TechnologyUpdateCategoryListView.as_view(), name="update-categories"),
    path("<int:pk>/", TechnologyUpdateDetailView.as_view(), name="update-detail"),
]
