"""Serializers for validating incoming n8n technology update payloads."""

from django.db.models import Q
from rest_framework import serializers

from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate


class N8NExplanationInputSerializer(serializers.Serializer):
    """Validate one profession-specific AI explanation entry from n8n."""

    profession = serializers.CharField(max_length=100)
    explanation_title = serializers.CharField(
        max_length=300, required=False, allow_blank=True, default=""
    )
    explanation_content = serializers.CharField()
    ai_model_provider = serializers.CharField(
        max_length=120, required=False, allow_blank=True, default=""
    )
    generated_date = serializers.DateTimeField(required=False, allow_null=True)

    def validate_profession(self, value: str) -> Profession:
        identifier = value.strip()
        profession = Profession.objects.filter(
            Q(slug__iexact=identifier) | Q(name__iexact=identifier),
            is_active=True,
        ).first()
        if profession is None:
            raise serializers.ValidationError(
                f"Unknown or inactive profession '{identifier}'. "
                "Provide a valid profession slug or name."
            )
        return profession

    def validate_explanation_content(self, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise serializers.ValidationError("Explanation content cannot be blank.")
        return clean


class N8NUpdateIngestSerializer(serializers.Serializer):
    """Validate incoming n8n JSON payload containing an update and AI explanations."""

    title = serializers.CharField(max_length=300)
    short_summary = serializers.CharField()
    original_content = serializers.CharField()
    source_name = serializers.CharField(max_length=150)
    original_source_url = serializers.URLField(max_length=1000)
    category = serializers.CharField(max_length=100)
    published_date = serializers.DateTimeField(required=False, allow_null=True)
    image_url = serializers.URLField(
        max_length=1000, required=False, allow_blank=True, default=""
    )
    status = serializers.ChoiceField(
        choices=TechnologyUpdate.Status.choices,
        required=False,
        default=TechnologyUpdate.Status.PUBLISHED,
    )
    explanations = N8NExplanationInputSerializer(many=True, allow_empty=False)

    def _validate_non_blank(self, value: str, field_label: str) -> str:
        clean = value.strip()
        if not clean:
            raise serializers.ValidationError(f"{field_label} cannot be blank.")
        return clean

    def validate_title(self, value: str) -> str:
        return self._validate_non_blank(value, "Title")

    def validate_short_summary(self, value: str) -> str:
        return self._validate_non_blank(value, "Short summary")

    def validate_original_content(self, value: str) -> str:
        return self._validate_non_blank(value, "Original content")

    def validate_source_name(self, value: str) -> str:
        return self._validate_non_blank(value, "Source name")

    def validate_category(self, value: str) -> str:
        return self._validate_non_blank(value, "Category")

    def validate_explanations(self, explanations: list[dict]) -> list[dict]:
        seen_ids: set[int] = set()
        for item in explanations:
            profession = item["profession"]
            if profession.id in seen_ids:
                raise serializers.ValidationError(
                    f"Duplicate explanation entry for profession '{profession.slug}'."
                )
            seen_ids.add(profession.id)
        return explanations
