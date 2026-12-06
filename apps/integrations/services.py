"""Transactional ingestion services for n8n technology updates."""

import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.explanations.models import AIExplanation
from apps.updates.models import TechnologyUpdate
from apps.updates.utils import canonicalize_url

logger = logging.getLogger(__name__)


class DuplicateUpdateError(Exception):
    """Raised when an incoming technology update matches an existing canonical URL."""

    def __init__(self, existing_update: TechnologyUpdate):
        self.existing_update = existing_update
        super().__init__(
            f"Technology update already exists (id={existing_update.id})."
        )


@transaction.atomic
def ingest_n8n_update(validated_data: dict) -> tuple[TechnologyUpdate, list[AIExplanation]]:
    """
    Atomically store a TechnologyUpdate and its profession-specific AIExplanations.
    Raises DuplicateUpdateError if canonical_source_url already exists.
    """
    canonical_url = canonicalize_url(validated_data["original_source_url"])
    existing = TechnologyUpdate.objects.filter(
        canonical_source_url=canonical_url
    ).first()
    if existing is not None:
        raise DuplicateUpdateError(existing)

    published_date = validated_data.get("published_date")
    if (
        validated_data.get("status", TechnologyUpdate.Status.PUBLISHED)
        == TechnologyUpdate.Status.PUBLISHED
        and published_date is None
    ):
        published_date = timezone.now()

    try:
        update = TechnologyUpdate.objects.create(
            title=validated_data["title"],
            short_summary=validated_data["short_summary"],
            original_content=validated_data["original_content"],
            source_name=validated_data["source_name"],
            original_source_url=validated_data["original_source_url"],
            published_date=published_date,
            category=validated_data["category"],
            image_url=validated_data.get("image_url", ""),
            status=validated_data.get("status", TechnologyUpdate.Status.PUBLISHED),
        )
    except IntegrityError as exc:
        existing_after_race = TechnologyUpdate.objects.filter(
            canonical_source_url=canonical_url
        ).first()
        if existing_after_race is not None:
            raise DuplicateUpdateError(existing_after_race) from exc
        raise

    now = timezone.now()
    explanation_objects = [
        AIExplanation(
            technology_update=update,
            profession=item["profession"],
            explanation_title=item.get("explanation_title", "").strip(),
            explanation_content=item["explanation_content"],
            ai_model_provider=item.get("ai_model_provider", "").strip(),
            generated_date=item.get("generated_date") or now,
        )
        for item in validated_data["explanations"]
    ]
    created_explanations = AIExplanation.objects.bulk_create(explanation_objects)
    return update, created_explanations
