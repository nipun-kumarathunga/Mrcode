"""Seed initial professions for Mr.CODE Portal."""

from django.db import migrations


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


def seed_professions(apps, schema_editor):
    Profession = apps.get_model("professions", "Profession")
    for item in INITIAL_PROFESSIONS:
        Profession.objects.update_or_create(
            slug=item["slug"],
            defaults={
                "name": item["name"],
                "description": item["description"],
                "display_order": item["display_order"],
                "is_active": True,
            },
        )


def unseed_professions(apps, schema_editor):
    Profession = apps.get_model("professions", "Profession")
    Profession.objects.filter(
        slug__in=[item["slug"] for item in INITIAL_PROFESSIONS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("professions", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_professions, reverse_code=unseed_professions),
    ]
