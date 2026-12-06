"""DRF serializers for professions."""

from rest_framework import serializers

from .models import Profession


class ProfessionSerializer(serializers.ModelSerializer):
    """Public serializer for active professions."""

    class Meta:
        model = Profession
        fields = ("id", "name", "slug", "description", "display_order")
        read_only_fields = fields
