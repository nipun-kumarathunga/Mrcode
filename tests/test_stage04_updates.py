"""Stage 04 tests for TechnologyUpdate, AIExplanation, filtering, search, and pagination."""

import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import update_user_profile
from apps.explanations.models import AIExplanation
from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate
from apps.updates.utils import canonicalize_url

User = get_user_model()


class TechnologyUpdateAndExplanationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dev_prof = Profession.objects.get(slug="software-developer")
        self.health_prof = Profession.objects.get(slug="healthcare-professional")
        self.teacher_prof = Profession.objects.get(slug="teacher-educator")

        self.dev_user = User.objects.create_user(
            username="dev_reader",
            email="devreader@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        update_user_profile(self.dev_user, profession=self.dev_prof)

        self.teacher_user = User.objects.create_user(
            username="teacher_reader",
            email="teacher@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        update_user_profile(self.teacher_user, profession=self.teacher_prof)

        self.unverified_user = User.objects.create_user(
            username="unverified_reader",
            email="unverifiedreader@example.com",
            password="StrongPass!2027",
            is_email_verified=False,
        )

        now = timezone.now()
        self.ai_update = TechnologyUpdate.objects.create(
            title="Autonomous Code Review Agents",
            short_summary="AI agents assist pull request reviews.",
            original_content="Detailed technical overview of static analysis and LLM code review.",
            source_name="DevNews",
            original_source_url="https://Example.COM/articles/code-review/?utm_source=x&ref=top/",
            published_date=now - timedelta(hours=2),
            category="Artificial Intelligence",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        self.cloud_update = TechnologyUpdate.objects.create(
            title="Serverless Postgres Autoscaling",
            short_summary="Managed Postgres scales to zero cleanly.",
            original_content="Cloud infrastructure update on connection pooling and cold starts.",
            source_name="CloudWeekly",
            original_source_url="https://example.com/articles/postgres-autoscale",
            published_date=now - timedelta(hours=5),
            category="Cloud",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        self.draft_update = TechnologyUpdate.objects.create(
            title="Unpublished Draft Briefing",
            short_summary="Still in review.",
            original_content="Draft content not yet approved.",
            source_name="Internal",
            original_source_url="https://example.com/articles/draft-only",
            category="Artificial Intelligence",
            status=TechnologyUpdate.Status.DRAFT,
        )

        AIExplanation.objects.create(
            technology_update=self.ai_update,
            profession=self.dev_prof,
            explanation_title="CI/CD Integration Patterns",
            explanation_content="Hook automated review bots into GitHub Actions checks.",
            ai_model_provider="gpt-4o",
        )
        AIExplanation.objects.create(
            technology_update=self.ai_update,
            profession=self.health_prof,
            explanation_title="Software Safety in Medical Devices",
            explanation_content="Helps audit clinical software compliance faster.",
            ai_model_provider="gpt-4o",
        )

    def test_canonical_url_prevents_duplicate_articles(self):
        self.assertEqual(
            canonicalize_url("HTTPS://Example.COM:443/news/item/?utm_campaign=spring&b=2&a=1#top"),
            "https://example.com/news/item?a=1&b=2",
        )
        with self.assertRaises(IntegrityError):
            TechnologyUpdate.objects.create(
                title="Duplicate URL variant",
                short_summary="Same article with different tracking params.",
                original_content="Body",
                source_name="DevNews",
                original_source_url="https://example.com/articles/code-review/?utm_source=y&ref=top/",
                category="Artificial Intelligence",
                status=TechnologyUpdate.Status.PUBLISHED,
            )

    def test_unique_explanation_per_update_and_profession(self):
        with self.assertRaises(IntegrityError):
            AIExplanation.objects.create(
                technology_update=self.ai_update,
                profession=self.dev_prof,
                explanation_content="Duplicate explanation for same profession.",
            )

    def test_unauthenticated_and_unverified_users_blocked(self):
        self.assertEqual(self.client.get("/api/updates/").status_code, 401)
        self.client.force_authenticate(user=self.unverified_user)
        self.assertEqual(self.client.get("/api/updates/").status_code, 403)
        self.assertEqual(
            self.client.get(f"/api/updates/{self.ai_update.id}/").status_code, 403
        )

    def test_only_published_updates_visible_and_draft_returns_404(self):
        self.client.force_authenticate(user=self.dev_user)
        resp = self.client.get("/api/updates/")
        self.assertEqual(resp.status_code, 200)
        ids = [item["id"] for item in resp.json()["results"]]
        self.assertEqual(ids, [self.ai_update.id, self.cloud_update.id])
        self.assertNotIn(self.draft_update.id, ids)

        draft_detail = self.client.get(f"/api/updates/{self.draft_update.id}/")
        self.assertEqual(draft_detail.status_code, 404)

    def test_category_filter_search_and_pagination(self):
        self.client.force_authenticate(user=self.dev_user)

        cat_resp = self.client.get("/api/updates/?category=Cloud")
        self.assertEqual(cat_resp.status_code, 200)
        self.assertEqual(cat_resp.json()["count"], 1)
        self.assertEqual(cat_resp.json()["results"][0]["id"], self.cloud_update.id)

        search_resp = self.client.get("/api/updates/?search=connection%20pooling")
        self.assertEqual(search_resp.status_code, 200)
        self.assertEqual(search_resp.json()["count"], 1)
        self.assertEqual(search_resp.json()["results"][0]["id"], self.cloud_update.id)

        page1 = self.client.get("/api/updates/?page=1&page_size=1")
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.json()["count"], 2)
        self.assertEqual(len(page1.json()["results"]), 1)
        self.assertIsNotNone(page1.json()["next"])

    def test_explanation_matches_user_profession_and_never_substitutes_other(self):
        # Developer receives developer explanation
        self.client.force_authenticate(user=self.dev_user)
        dev_detail = self.client.get(f"/api/updates/{self.ai_update.id}/")
        self.assertEqual(dev_detail.status_code, 200)
        dev_data = dev_detail.json()
        self.assertTrue(dev_data["has_profession_explanation"])
        self.assertEqual(dev_data["explanation_status"], "available")
        self.assertEqual(
            dev_data["user_profession_explanation"]["profession"]["slug"],
            "software-developer",
        )
        self.assertEqual(
            dev_data["original_source_url"],
            self.ai_update.original_source_url,
        )

        # Teacher does NOT receive Software Developer or Healthcare explanation silently
        self.client.force_authenticate(user=self.teacher_user)
        teacher_detail = self.client.get(f"/api/updates/{self.ai_update.id}/")
        self.assertEqual(teacher_detail.status_code, 200)
        teacher_data = teacher_detail.json()
        self.assertFalse(teacher_data["has_profession_explanation"])
        self.assertEqual(
            teacher_data["explanation_status"], "unavailable_for_profession"
        )
        self.assertIsNone(teacher_data["user_profession_explanation"])
        self.assertEqual(
            teacher_data["short_summary"], "AI agents assist pull request reviews."
        )

    def test_seed_sample_updates_command_is_idempotent(self):
        call_command("seed_sample_updates", stdout=io.StringIO())
        count_after_first = TechnologyUpdate.objects.count()
        call_command("seed_sample_updates", stdout=io.StringIO())
        self.assertEqual(TechnologyUpdate.objects.count(), count_after_first)
