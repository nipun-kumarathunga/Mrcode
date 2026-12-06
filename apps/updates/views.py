"""REST API views for browsing, filtering, and viewing TechnologyUpdates."""

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsVerifiedUser
from apps.explanations.services import get_user_profession
from apps.professions.serializers import ProfessionSerializer

from .serializers import TechnologyUpdateDetailSerializer, TechnologyUpdateListSerializer
from .services import (
    get_personalized_updates_queryset,
    get_published_categories,
    get_published_update_detail,
    get_published_updates_queryset,
)


class TechnologyUpdatePagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class TechnologyUpdateListView(APIView):
    """List published technology updates with category filter, search, and pagination."""

    permission_classes = [IsVerifiedUser]

    def get(self, request):
        category = request.query_params.get("category")
        search = request.query_params.get("search") or request.query_params.get("q")
        queryset = get_published_updates_queryset(
            category=category, search=search, user=request.user
        )

        paginator = TechnologyUpdatePagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = TechnologyUpdateListSerializer(
            page, many=True, context={"request": request}
        )
        return paginator.get_paginated_response(serializer.data)


class PersonalizedFeedView(APIView):
    """
    Return the personalized technology feed for the authenticated verified user,
    prioritizing updates relevant to their profession and interests while allowing
    exploration of all published updates.
    """

    permission_classes = [IsVerifiedUser]

    def get(self, request):
        category = request.query_params.get("category")
        search = request.query_params.get("search") or request.query_params.get("q")
        only_with_explanation = (
            request.query_params.get("only_with_explanation", "").strip().lower()
            in {"1", "true", "yes"}
        )

        queryset = get_personalized_updates_queryset(
            user=request.user,
            category=category,
            search=search,
            only_with_explanation=only_with_explanation,
        )

        paginator = TechnologyUpdatePagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = TechnologyUpdateListSerializer(
            page, many=True, context={"request": request}
        )
        response = paginator.get_paginated_response(serializer.data)
        profession = get_user_profession(request.user)
        response.data["profession"] = (
            ProfessionSerializer(profession).data if profession is not None else None
        )
        return response


class TechnologyUpdateDetailView(APIView):
    """Retrieve a single published technology update and matching profession explanation."""

    permission_classes = [IsVerifiedUser]

    def get(self, request, pk: int):
        update = get_published_update_detail(update_id=pk, user=request.user)
        serializer = TechnologyUpdateDetailSerializer(
            update, context={"request": request}
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class TechnologyUpdateCategoryListView(APIView):
    """Return distinct categories present across published technology updates."""

    permission_classes = [IsVerifiedUser]

    def get(self, request):
        return Response(
            {"categories": get_published_categories()},
            status=status.HTTP_200_OK,
        )
