from django.contrib import admin

from apps.explanations.models import AIExplanation

from .models import TechnologyUpdate


class AIExplanationInline(admin.StackedInline):
    model = AIExplanation
    extra = 0
    fields = (
        "profession",
        "explanation_title",
        "explanation_content",
        "ai_model_provider",
        "generated_date",
    )


@admin.register(TechnologyUpdate)
class TechnologyUpdateAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "source_name",
        "status",
        "published_date",
        "created_at",
    )
    list_filter = ("status", "category", "source_name")
    search_fields = ("title", "short_summary", "original_content", "source_name")
    readonly_fields = ("canonical_source_url", "created_at", "updated_at")
    inlines = [AIExplanationInline]
