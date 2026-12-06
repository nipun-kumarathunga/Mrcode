"""Idempotent management command to seed initial Mr.CODE Portal professions."""

from django.core.management.base import BaseCommand

from apps.professions.models import Profession

INITIAL_PROFESSIONS = [
    {
        "name": "Software Developer",
        "slug": "software-developer",
        "description": "Technical implementation, architecture, tooling, and engineering opportunities.",
        "display_order": 1,
    },
    {
        "name": "Healthcare Professional",
        "slug": "healthcare-professional",
        "description": "Clinical applications, patient care, diagnostics, and healthcare impacts.",
        "display_order": 2,
    },
    {
        "name": "Business Owner",
        "slug": "business-owner",
        "description": "Commercial opportunities, operational improvements, and market strategy.",
        "display_order": 3,
    },
    {
        "name": "Teacher / Educator",
        "slug": "teacher-educator",
        "description": "Educational applications, curriculum innovation, and learning opportunities.",
        "display_order": 4,
    },
    {
        "name": "University Student",
        "slug": "university-student",
        "description": "Academic relevance, career readiness, projects, and emerging skills.",
        "display_order": 5,
    },
    {
        "name": "Other",
        "slug": "other",
        "description": "General interdisciplinary perspective on emerging technology updates.",
        "display_order": 6,
    },
]


class Command(BaseCommand):
    help = "Seed initial professions for Mr.CODE Portal."

    def handle(self, *args, **options):
        created_count = 0
        for item in INITIAL_PROFESSIONS:
            _, created = Profession.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "display_order": item["display_order"],
                    "is_active": True,
                },
            )
            if created:
                created_count += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Professions synced ({len(INITIAL_PROFESSIONS)} total, {created_count} newly created)."
            )
        )
