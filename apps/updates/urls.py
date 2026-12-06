"""URL routes for technology updates API."""

from django.urls import path

from apps.reactions.views import FireReactionView

from .views import (
    PersonalizedFeedView,
    TechnologyUpdateCategoryListView,
    TechnologyUpdateDetailView,
    TechnologyUpdateListView,
)

app_name = "updates_api"

urlpatterns = [
    path("", TechnologyUpdateListView.as_view(), name="update-list"),
    path("personalized/", PersonalizedFeedView.as_view(), name="update-personalized"),
    path("categories/", TechnologyUpdateCategoryListView.as_view(), name="update-categories"),
    path("<int:pk>/", TechnologyUpdateDetailView.as_view(), name="update-detail"),
    path("<int:pk>/react/", FireReactionView.as_view(), name="update-react"),
]
