"""Stage 05 tests for personalized feeds, Fire reactions, and user permissions."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import update_user_profile
from apps.explanations.models import AIExplanation
from apps.professions.models import Profession
from apps.reactions.models import Reaction
from apps.updates.models import TechnologyUpdate

User = get_user_model()


class PersonalizedFeedAndReactionsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dev_prof = Profession.objects.get(slug="software-developer")
        self.health_prof = Profession.objects.get(slug="healthcare-professional")

        self.dev_user = User.objects.create_user(
            username="feed_dev",
            email="feeddev@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        update_user_profile(
            self.dev_user,
            profession=self.dev_prof,
            interests=["Quantum"],
        )

        self.health_user = User.objects.create_user(
            username="feed_health",
            email="feedhealth@example.com",
            password="StrongPass!2027",
            is_email_verified=True,
        )
        update_user_profile(self.health_user, profession=self.health_prof)

        self.unverified_user = User.objects.create_user(
            username="feed_unverified",
            email="feedunverified@example.com",
            password="StrongPass!2027",
            is_email_verified=False,
        )

        now = timezone.now()
        # Newer update WITHOUT dev explanation
        self.general_newest = TechnologyUpdate.objects.create(
            title="General Robotics Hardware Launch",
            short_summary="New robotic actuators ship globally.",
            original_content="Hardware details.",
            source_name="HardwareDaily",
            original_source_url="https://example.com/robotics-hardware",
            published_date=now - timedelta(hours=1),
            category="Robotics",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        # Slightly older update WITH dev explanation
        self.dev_explained = TechnologyUpdate.objects.create(
            title="Typed Async Python Runtime",
            short_summary="Faster async execution for web APIs.",
            original_content="Technical benchmark details.",
            source_name="PyNews",
            original_source_url="https://example.com/typed-async-python",
            published_date=now - timedelta(hours=3),
            category="Backend",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        # Update matching user's interest ("Quantum") AND having dev explanation
        self.interest_and_dev = TechnologyUpdate.objects.create(
            title="Quantum SDK Emulator Released",
            short_summary="Simulate quantum circuits locally.",
            original_content="SDK announcement.",
            source_name="QuantumToday",
            original_source_url="https://example.com/quantum-sdk",
            published_date=now - timedelta(hours=6),
            category="Quantum Computing",
            status=TechnologyUpdate.Status.PUBLISHED,
        )
        self.draft_update = TechnologyUpdate.objects.create(
            title="Draft Secret Update",
            short_summary="Not published.",
            original_content="Hidden.",
            source_name="Internal",
            original_source_url="https://example.com/draft-secret",
            category="Backend",
            status=TechnologyUpdate.Status.DRAFT,
        )

        AIExplanation.objects.create(
            technology_update=self.dev_explained,
            profession=self.dev_prof,
            explanation_title="Async Backend Impact",
            explanation_content="Improves Django ASGI throughput.",
        )
        AIExplanation.objects.create(
            technology_update=self.interest_and_dev,
            profession=self.dev_prof,
            explanation_title="Developer SDK Overview",
            explanation_content="Python bindings integrate cleanly in CI.",
        )
        AIExplanation.objects.create(
            technology_update=self.general_newest,
            profession=self.health_prof,
            explanation_title="Surgical Robotics",
            explanation_content="Precision actuators aid minimally invasive care.",
        )

    def test_permissions_block_anonymous_and_unverified_users(self):
        self.assertEqual(self.client.get("/api/updates/personalized/").status_code, 401)
        self.assertEqual(
            self.client.post(f"/api/updates/{self.dev_explained.id}/react/").status_code,
            401,
        )

        self.client.force_authenticate(user=self.unverified_user)
        self.assertEqual(self.client.get("/api/updates/personalized/").status_code, 403)
        self.assertEqual(
            self.client.post(f"/api/updates/{self.dev_explained.id}/react/").status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/api/updates/{self.dev_explained.id}/react/").status_code,
            403,
        )

    def test_personalized_feed_prioritizes_profession_and_interest_and_keeps_others_explorable(self):
        self.client.force_authenticate(user=self.dev_user)
        resp = self.client.get("/api/updates/personalized/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["profession"]["slug"], "software-developer")

        # 1st: has dev explanation + matches interest ("Quantum")
        # 2nd: has dev explanation
        # 3rd: published update without dev explanation (still explorable, never shows health explanation!)
        ids = [item["id"] for item in data["results"]]
        self.assertEqual(
            ids,
            [self.interest_and_dev.id, self.dev_explained.id, self.general_newest.id],
        )
        self.assertNotIn(self.draft_update.id, ids)

        third = data["results"][2]
        self.assertFalse(third["has_profession_explanation"])
        self.assertEqual(third["explanation_status"], "unavailable_for_profession")
        self.assertIsNone(third["user_profession_explanation"])
        self.assertEqual(third["short_summary"], "New robotic actuators ship globally.")
        self.assertEqual(
            third["original_source_url"], "https://example.com/robotics-hardware"
        )

        # Filtering to only updates with a matching profession explanation
        only_exp = self.client.get(
            "/api/updates/personalized/?only_with_explanation=true"
        )
        self.assertEqual(only_exp.status_code, 200)
        self.assertEqual(
            [item["id"] for item in only_exp.json()["results"]],
            [self.interest_and_dev.id, self.dev_explained.id],
        )

    def test_fire_reaction_add_idempotency_count_and_remove(self):
        self.client.force_authenticate(user=self.dev_user)

        # Add reaction -> 201 Created
        add_resp = self.client.post(f"/api/updates/{self.dev_explained.id}/react/")
        self.assertEqual(add_resp.status_code, 201)
        self.assertEqual(add_resp.json()["fire_count"], 1)
        self.assertTrue(add_resp.json()["user_has_reacted"])
        self.assertTrue(add_resp.json()["created"])

        # Duplicate POST does not create a second DB row
        dup_resp = self.client.post(f"/api/updates/{self.dev_explained.id}/react/")
        self.assertEqual(dup_resp.status_code, 200)
        self.assertEqual(dup_resp.json()["fire_count"], 1)
        self.assertFalse(dup_resp.json()["created"])
        self.assertEqual(
            Reaction.objects.filter(
                user=self.dev_user, technology_update=self.dev_explained
            ).count(),
            1,
        )

        # Second user also reacts -> fire_count becomes 2
        self.client.force_authenticate(user=self.health_user)
        second_resp = self.client.post(f"/api/updates/{self.dev_explained.id}/react/")
        self.assertEqual(second_resp.status_code, 201)
        self.assertEqual(second_resp.json()["fire_count"], 2)

        # Feed & detail reflect accurate fire_count and user_has_reacted
        detail = self.client.get(f"/api/updates/{self.dev_explained.id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["fire_count"], 2)
        self.assertTrue(detail.json()["user_has_reacted"])

        # Remove reaction -> fire_count becomes 1
        del_resp = self.client.delete(f"/api/updates/{self.dev_explained.id}/react/")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.json()["removed"])
        self.assertFalse(del_resp.json()["user_has_reacted"])
        self.assertEqual(del_resp.json()["fire_count"], 1)

    def test_reaction_db_constraint_and_draft_update_blocking(self):
        Reaction.objects.create(
            user=self.dev_user,
            technology_update=self.dev_explained,
            reaction_type=Reaction.ReactionType.FIRE,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Reaction.objects.create(
                user=self.dev_user,
                technology_update=self.dev_explained,
                reaction_type=Reaction.ReactionType.FIRE,
            )

        self.client.force_authenticate(user=self.dev_user)
        draft_react = self.client.post(f"/api/updates/{self.draft_update.id}/react/")
        self.assertEqual(draft_react.status_code, 404)
