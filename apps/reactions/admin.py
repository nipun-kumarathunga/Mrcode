from django.contrib import admin

from .models import Reaction


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    list_display = ("user", "technology_update", "reaction_type", "created_at")
    list_filter = ("reaction_type", "created_at")
    search_fields = ("user__username", "user__email", "technology_update__title")
    readonly_fields = ("created_at",)
