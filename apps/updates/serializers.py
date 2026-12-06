"""DRF serializers for TechnologyUpdate list and detail responses."""

from rest_framework import serializers

from apps.explanations.serializers import AIExplanationSerializer
from apps.explanations.services import get_explanation_for_profession, get_user_profession
from apps.reactions.models import Reaction

from .models import TechnologyUpdate


class TechnologyUpdateListSerializer(serializers.ModelSerializer):
    """Summary serializer for published technology updates with explanation & reactions."""

    user_profession_explanation = serializers.SerializerMethodField()
    has_profession_explanation = serializers.SerializerMethodField()
    explanation_status = serializers.SerializerMethodField()
    fire_count = serializers.SerializerMethodField()
    user_has_reacted = serializers.SerializerMethodField()

    class Meta:
        model = TechnologyUpdate
        fields = (
            "id",
            "title",
            "short_summary",
            "source_name",
            "original_source_url",
            "published_date",
            "category",
            "image_url",
            "status",
            "fire_count",
            "user_has_reacted",
            "has_profession_explanation",
            "explanation_status",
            "user_profession_explanation",
            "created_at",
        )
        read_only_fields = fields

    def _get_matched_explanation(self, obj: TechnologyUpdate):
        cache_attr = "_cached_matched_explanations"
        cache = getattr(self, cache_attr, None)
        if cache is None:
            cache = {}
            setattr(self, cache_attr, cache)

        if obj.pk not in cache:
            request = self.context.get("request")
            user = getattr(request, "user", None) if request else None
            profession = get_user_profession(user)
            cache[obj.pk] = (profession, get_explanation_for_profession(obj, profession))
        return cache[obj.pk]

    def get_user_profession_explanation(self, obj: TechnologyUpdate):
        _, explanation = self._get_matched_explanation(obj)
        if explanation is None:
            return None
        return AIExplanationSerializer(explanation).data

    def get_has_profession_explanation(self, obj: TechnologyUpdate) -> bool:
        _, explanation = self._get_matched_explanation(obj)
        return explanation is not None

    def get_explanation_status(self, obj: TechnologyUpdate) -> str:
        profession, explanation = self._get_matched_explanation(obj)
        if profession is None:
            return "profession_not_selected"
        if explanation is None:
            return "unavailable_for_profession"
        return "available"

    def get_fire_count(self, obj: TechnologyUpdate) -> int:
        annotated = getattr(obj, "fire_count", None)
        if annotated is not None:
            return int(annotated)
        return obj.reactions.filter(reaction_type=Reaction.ReactionType.FIRE).count()

    def get_user_has_reacted(self, obj: TechnologyUpdate) -> bool:
        annotated = getattr(obj, "user_has_reacted", None)
        if annotated is not None:
            return bool(annotated)
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        if not user or not user.is_authenticated:
            return False
        return obj.reactions.filter(
            user=user,
            reaction_type=Reaction.ReactionType.FIRE,
        ).exists()


class TechnologyUpdateDetailSerializer(TechnologyUpdateListSerializer):
    """Detailed serializer including original content and timestamps."""

    class Meta(TechnologyUpdateListSerializer.Meta):
        fields = TechnologyUpdateListSerializer.Meta.fields + (
            "original_content",
            "updated_at",
        )
        read_only_fields = fields
