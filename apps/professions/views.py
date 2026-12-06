"""DRF views for professions."""

from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny

from .models import Profession
from .serializers import ProfessionSerializer


class ProfessionListView(ListAPIView):
    """List active professions ordered for onboarding and profile selection."""

    permission_classes = [AllowAny]
    serializer_class = ProfessionSerializer
    pagination_class = None

    def get_queryset(self):
        return Profession.objects.filter(is_active=True).order_by(
            "display_order", "name"
        )
