"""Management command to seed sample technology updates and AI explanations for development."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.explanations.models import AIExplanation
from apps.professions.models import Profession
from apps.updates.models import TechnologyUpdate
from apps.updates.utils import canonicalize_url


SAMPLE_UPDATES = [
    {
        "title": "Open-Weight Multimodal Reasoning Models Reach Edge Devices",
        "short_summary": (
            "New quantized multimodal models run locally on laptops and clinical workstations, "
            "lowering latency and improving data privacy."
        ),
        "original_content": (
            "Researchers released compact open-weight multimodal models capable of processing "
            "text, charts, and images offline with reduced memory footprints, enabling on-premise "
            "deployment without sending sensitive records to external cloud APIs."
        ),
        "source_name": "TechPulse Daily",
        "original_source_url": "https://example.com/news/open-weight-multimodal-edge",
        "category": "Artificial Intelligence",
        "image_url": "https://images.example.com/edge-ai.jpg",
        "status": TechnologyUpdate.Status.PUBLISHED,
        "days_ago": 1,
        "explanations": {
            "software-developer": {
                "title": "Local Inference APIs & Quantized Deployment",
                "content": (
                    "Developers can embed 4-bit quantized vision-language models behind local REST "
                    "or WebGPU runtimes, cutting API costs and enabling offline-first desktop and mobile apps."
                ),
            },
            "healthcare-professional": {
                "title": "Privacy-Preserving Clinical Triage Support",
                "content": (
                    "Hospitals can run documentation and imaging-note assistants inside local networks, "
                    "keeping patient records on-premise while speeding up intake workflows."
                ),
            },
            "business-owner": {
                "title": "Lower AI Operating Costs & Predictable Budgets",
                "content": (
                    "Small and mid-sized firms can adopt document automation on existing hardware "
                    "without unpredictable per-token cloud bills."
                ),
            },
            "teacher-educator": {
                "title": "Offline Classroom Study Assistants",
                "content": (
                    "Schools with limited internet bandwidth can host interactive STEM tutoring tools "
                    "on lab computers without student data leaving the campus."
                ),
            },
            "university-student": {
                "title": "Build Zero-Cost AI Capstone Projects",
                "content": (
                    "Students can experiment with multimodal agents directly on personal laptops "
                    "for university capstone prototypes without needing paid cloud GPU credits."
                ),
            },
        },
    },
    {
        "title": "Zero-Trust API Gateways Adopt Continuous Identity Verification",
        "short_summary": (
            "Modern API gateways now combine short-lived cryptographic tokens with real-time "
            "behavioral risk scoring to block credential replay attacks."
        ),
        "original_content": (
            "Enterprise security vendors announced native support for continuous session evaluation "
            "at the API gateway layer, automatically revoking compromised tokens before lateral movement occurs."
        ),
        "source_name": "CyberWire Briefing",
        "original_source_url": "https://example.com/news/zero-trust-api-gateways",
        "category": "Cybersecurity",
        "image_url": "https://images.example.com/zero-trust.jpg",
        "status": TechnologyUpdate.Status.PUBLISHED,
        "days_ago": 2,
        "explanations": {
            "software-developer": {
                "title": "Short-Lived JWTs & Gateway Policy Hooks",
                "content": (
                    "Pair short-lived JWT access tokens with refresh rotation and gateway-level rate "
                    "limits to harden microservices against token theft."
                ),
            },
            "business-owner": {
                "title": "Reduced Breach Exposure for SaaS Operations",
                "content": (
                    "Automated token revocation lowers the risk of costly account-takeover incidents "
                    "and simplifies compliance audits."
                ),
            },
        },
    },
    {
        "title": "WebAssembly Component Model Standardizes Cross-Language Plugins",
        "short_summary": (
            "The stabilized Wasm Component Model lets teams run sandboxed Rust, Python, and Go "
            "modules inside a single host runtime."
        ),
        "original_content": (
            "Cloud-native maintainers finalized core interfaces for the WebAssembly Component Model, "
            "allowing portable, capability-sandboxed plugins across web servers and edge workers."
        ),
        "source_name": "Cloud Native Weekly",
        "original_source_url": "https://example.com/news/wasm-component-model",
        "category": "Cloud & DevOps",
        "image_url": "",
        "status": TechnologyUpdate.Status.PUBLISHED,
        "days_ago": 3,
        "explanations": {
            "software-developer": {
                "title": "Polyglot Sandboxed Extensions Without Containers",
                "content": (
                    "Teams can ship user-defined plugins with near-native startup times and strict "
                    "memory/network isolation using WIT interface definitions."
                ),
            },
        },
    },
]


class Command(BaseCommand):
    help = "Seed sample TechnologyUpdate and AIExplanation records for local testing."

    def handle(self, *args, **options):
        professions_by_slug = {p.slug: p for p in Profession.objects.all()}
        now = timezone.now()
        updates_created = 0
        explanations_created = 0

        for item in SAMPLE_UPDATES:
            canonical = canonicalize_url(item["original_source_url"])
            update, created = TechnologyUpdate.objects.update_or_create(
                canonical_source_url=canonical,
                defaults={
                    "title": item["title"],
                    "short_summary": item["short_summary"],
                    "original_content": item["original_content"],
                    "source_name": item["source_name"],
                    "original_source_url": item["original_source_url"],
                    "category": item["category"],
                    "image_url": item["image_url"],
                    "status": item["status"],
                    "published_date": now - timedelta(days=item["days_ago"]),
                },
            )
            if created:
                updates_created += 1

            for slug, exp_data in item["explanations"].items():
                profession = professions_by_slug.get(slug)
                if profession is None:
                    continue
                _, exp_created = AIExplanation.objects.update_or_create(
                    technology_update=update,
                    profession=profession,
                    defaults={
                        "explanation_title": exp_data["title"],
                        "explanation_content": exp_data["content"],
                        "ai_model_provider": "sample-seed",
                        "generated_date": now,
                    },
                )
                if exp_created:
                    explanations_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Sample data synced: {updates_created} updates created, "
                f"{explanations_created} explanations created."
            )
        )
