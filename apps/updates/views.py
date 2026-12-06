"""REST API views for browsing, filtering, and viewing TechnologyUpdates."""

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsVerifiedUser

from .serializers import TechnologyUpdateDetailSerializer, TechnologyUpdateListSerializer
from .services import (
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
        queryset = get_published_updates_queryset(category=category, search=search)

        paginator = TechnologyUpdatePagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = TechnologyUpdateListSerializer(
            page, many=True, context={"request": request}
        )
        return paginator.get_paginated_response(serializer.data)


class TechnologyUpdateDetailView(APIView):
    """Retrieve a single published technology update and matching profession explanation."""

    permission_classes = [IsVerifiedUser]

    def get(self, request, pk: int):
        update = get_published_update_detail(update_id=pk)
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
