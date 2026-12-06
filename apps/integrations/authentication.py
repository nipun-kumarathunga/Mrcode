"""Authentication and permission classes for n8n webhook integrations."""

import hmac
import logging

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework.permissions import BasePermission

logger = logging.getLogger(__name__)


class IntegrationNotConfigured(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "n8n integration secret is not configured on the server."
    default_code = "integration_not_configured"


class N8NWebhookAuthentication(BaseAuthentication):
    """
    Authenticate n8n requests using a shared secret in `X-N8N-Webhook-Secret`
    or `Authorization: Bearer <secret>` via constant-time comparison.
    """

    keyword = "Bearer"

    def authenticate_header(self, request) -> str:
        return 'Bearer realm="n8n"'

    def _extract_secret(self, request) -> str:
        header_secret = request.headers.get("X-N8N-Webhook-Secret", "").strip()
        if header_secret:
            return header_secret

        auth_header = request.headers.get("Authorization", "").strip()
        if auth_header.lower().startswith("bearer "):
            return auth_header[7:].strip()

        return ""

    def authenticate(self, request):
        configured_secret = getattr(settings, "N8N_WEBHOOK_SECRET", "") or ""
        if not configured_secret:
            logger.error("n8n webhook rejected: N8N_WEBHOOK_SECRET is not configured.")
            raise IntegrationNotConfigured()

        provided_secret = self._extract_secret(request)
        if not provided_secret:
            logger.warning(
                "n8n webhook authentication failed: missing secret header (path=%s).",
                request.path,
            )
            return None

        if not hmac.compare_digest(provided_secret, configured_secret):
            logger.warning(
                "n8n webhook authentication failed: invalid integration secret (path=%s).",
                request.path,
            )
            raise AuthenticationFailed("Invalid n8n integration secret.")

        return (AnonymousUser(), "n8n_webhook")


class IsN8NWebhookClient(BasePermission):
    """Allow access only when request was authenticated by N8NWebhookAuthentication."""

    message = "Valid n8n integration secret is required."

    def has_permission(self, request, view) -> bool:
        return request.auth == "n8n_webhook"
