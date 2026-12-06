"""Stage 06 tests for n8n webhook integration, authentication, deduplication, and atomicity."""

from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.explanations.models import AIExplanation
from apps.updates.models import TechnologyUpdate


@override_settings(N8N_WEBHOOK_SECRET="test-super-secret-n8n-key")
class N8NIntegrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.endpoint = "/api/integrations/n8n/updates/"
        self.valid_payload = {
            "title": "Next-Gen Edge AI Inference Engine",
            "short_summary": "Runs transformer models locally with 60% less memory.",
            "original_content": "Full technical article discussing quantization and memory bandwidth.",
            "source_name": "AI Engineering Weekly",
            "original_source_url": "https://Example.COM/news/edge-ai/?utm_source=n8n&ref=feed/",
            "category": "Artificial Intelligence",
            "image_url": "https://images.example.com/edge.png",
            "status": "published",
            "explanations": [
                {
                    "profession": "software-developer",
                    "explanation_title": "Runtime Integration",
                    "explanation_content": "Use Python bindings for low-latency local inference.",
                    "ai_model_provider": "gemini-2.5-flash",
                },
                {
                    "profession": "Business Owner",
                    "explanation_title": "Lower Infrastructure Spend",
                    "explanation_content": "Reduce recurring GPU cloud bills for internal tools.",
                    "ai_model_provider": "gemini-2.5-flash",
                },
            ],
        }

    def test_missing_or_invalid_secret_rejected_and_not_logged_in_logs(self):
        missing = self.client.post(self.endpoint, self.valid_payload, format="json")
        self.assertEqual(missing.status_code, 401)

        with self.assertLogs("apps.integrations", level="WARNING") as cm:
            wrong = self.client.post(
                self.endpoint,
                self.valid_payload,
                format="json",
                HTTP_X_N8N_WEBHOOK_SECRET="wrong-secret-value-999",
            )
        self.assertEqual(wrong.status_code, 401)
        joined_logs = "\n".join(cm.output)
        self.assertNotIn("wrong-secret-value-999", joined_logs)
        self.assertNotIn("test-super-secret-n8n-key", joined_logs)

    @override_settings(N8N_WEBHOOK_SECRET="")
    def test_unconfigured_server_secret_returns_503(self):
        resp = self.client.post(
            self.endpoint,
            self.valid_payload,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="anything",
        )
        self.assertEqual(resp.status_code, 503)

    def test_valid_ingestion_with_header_and_bearer_auth(self):
        resp = self.client.post(
            self.endpoint,
            self.valid_payload,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(body["explanations_created"], 2)
        self.assertEqual(
            body["professions"], ["software-developer", "business-owner"]
        )
        self.assertEqual(
            body["update"]["canonical_source_url"],
            "https://example.com/news/edge-ai",
        )

        update = TechnologyUpdate.objects.get(pk=body["update"]["id"])
        self.assertEqual(update.explanations.count(), 2)

        # Second update using Authorization: Bearer header works too
        second_payload = {
            **self.valid_payload,
            "title": "Second Update via Bearer",
            "original_source_url": "https://example.com/news/second-item",
        }
        resp2 = self.client.post(
            self.endpoint,
            second_payload,
            format="json",
            HTTP_AUTHORIZATION="Bearer test-super-secret-n8n-key",
        )
        self.assertEqual(resp2.status_code, 201)

    def test_duplicate_canonical_url_returns_409_conflict(self):
        first = self.client.post(
            self.endpoint,
            self.valid_payload,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(first.status_code, 201)

        duplicate_variant = {
            **self.valid_payload,
            "original_source_url": "https://example.com/news/edge-ai?utm_medium=social",
        }
        dup_resp = self.client.post(
            self.endpoint,
            duplicate_variant,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(dup_resp.status_code, 409)
        self.assertEqual(dup_resp.json()["code"], "duplicate_update")
        self.assertEqual(TechnologyUpdate.objects.count(), 1)

    def test_invalid_json_and_validation_errors_do_not_save_partial_data(self):
        malformed = self.client.post(
            self.endpoint,
            data="{not-valid-json",
            content_type="application/json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed.json()["code"], "invalid_json")

        # Unknown profession
        bad_prof = {
            **self.valid_payload,
            "explanations": [
                {
                    "profession": "unknown-role",
                    "explanation_content": "Some text",
                }
            ],
        }
        bad_prof_resp = self.client.post(
            self.endpoint,
            bad_prof,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(bad_prof_resp.status_code, 400)
        self.assertEqual(bad_prof_resp.json()["code"], "validation_error")
        self.assertEqual(TechnologyUpdate.objects.count(), 0)
        self.assertEqual(AIExplanation.objects.count(), 0)

        # Duplicate profession within payload
        dup_prof = {
            **self.valid_payload,
            "explanations": [
                {"profession": "software-developer", "explanation_content": "One"},
                {"profession": "Software Developer", "explanation_content": "Two"},
            ],
        }
        dup_prof_resp = self.client.post(
            self.endpoint,
            dup_prof,
            format="json",
            HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
        )
        self.assertEqual(dup_prof_resp.status_code, 400)
        self.assertEqual(TechnologyUpdate.objects.count(), 0)

    def test_atomic_rollback_on_explanation_persistence_failure(self):
        with patch(
            "apps.integrations.services.AIExplanation.objects.bulk_create",
            side_effect=RuntimeError("Simulated DB failure"),
        ):
            resp = self.client.post(
                self.endpoint,
                self.valid_payload,
                format="json",
                HTTP_X_N8N_WEBHOOK_SECRET="test-super-secret-n8n-key",
            )
        self.assertEqual(resp.status_code, 500)
        self.assertEqual(TechnologyUpdate.objects.count(), 0)
        self.assertEqual(AIExplanation.objects.count(), 0)
