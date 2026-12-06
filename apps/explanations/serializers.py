"""DRF serializers for AIExplanation."""

from rest_framework import serializers

from apps.professions.serializers import ProfessionSerializer

from .models import AIExplanation


class AIExplanationSerializer(serializers.ModelSerializer):
    """Serialize a profession-specific AI explanation."""

    profession = ProfessionSerializer(read_only=True)

    class Meta:
        model = AIExplanation
        fields = (
            "id",
            "profession",
            "explanation_title",
            "explanation_content",
            "generated_date",
            "ai_model_provider",
        )
        read_only_fields = fields
