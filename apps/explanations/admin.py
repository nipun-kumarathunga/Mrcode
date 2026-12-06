from django.contrib import admin

from .models import AIExplanation


@admin.register(AIExplanation)
class AIExplanationAdmin(admin.ModelAdmin):
    list_display = (
        "technology_update",
        "profession",
        "explanation_title",
        "ai_model_provider",
        "generated_date",
    )
    list_filter = ("profession", "ai_model_provider")
    search_fields = (
        "technology_update__title",
        "explanation_title",
        "explanation_content",
    )
    readonly_fields = ("created_at", "updated_at")
