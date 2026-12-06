"""REST API views for n8n automation webhooks."""

import logging

from rest_framework import status
from rest_framework.exceptions import ParseError, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import IsN8NWebhookClient, N8NWebhookAuthentication
from .serializers import N8NUpdateIngestSerializer
from .services import DuplicateUpdateError, ingest_n8n_update

logger = logging.getLogger(__name__)


class N8NUpdateIngestView(APIView):
    """
    Receive processed technology updates and profession-specific AI explanations
    from Nimesha's n8n automation workflow.
    """

    authentication_classes = [N8NWebhookAuthentication]
    permission_classes = [IsN8NWebhookClient]

    def post(self, request):
        try:
            payload = request.data
        except ParseError:
            logger.warning("n8n webhook rejected: malformed JSON payload.")
            return Response(
                {"detail": "Malformed JSON request body.", "code": "invalid_json"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = N8NUpdateIngestSerializer(data=payload)
        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError as exc:
            logger.warning(
                "n8n webhook validation failed: fields=%s",
                list(exc.detail.keys()) if isinstance(exc.detail, dict) else "payload",
            )
            return Response(
                {
                    "detail": "Validation failed for n8n update payload.",
                    "code": "validation_error",
                    "errors": exc.detail,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            update, explanations = ingest_n8n_update(serializer.validated_data)
        except DuplicateUpdateError as exc:
            logger.info(
                "n8n webhook skipped duplicate update (existing_id=%s).",
                exc.existing_update.id,
            )
            return Response(
                {
                    "detail": "A technology update with this canonical source URL already exists.",
                    "code": "duplicate_update",
                    "existing_update_id": exc.existing_update.id,
                    "canonical_source_url": exc.existing_update.canonical_source_url,
                },
                status=status.HTTP_409_CONFLICT,
            )
        except Exception:
            logger.exception("Unexpected failure while ingesting n8n update.")
            return Response(
                {
                    "detail": "Failed to store technology update due to a server error.",
                    "code": "ingestion_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "detail": "Technology update and AI explanations stored successfully.",
                "update": {
                    "id": update.id,
                    "title": update.title,
                    "category": update.category,
                    "status": update.status,
                    "canonical_source_url": update.canonical_source_url,
                    "published_date": update.published_date,
                },
                "explanations_created": len(explanations),
                "professions": [exp.profession.slug for exp in explanations],
            },
            status=status.HTTP_201_CREATED,
        )
