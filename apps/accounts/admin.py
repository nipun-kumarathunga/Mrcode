from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, UserInterest, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "username",
        "email",
        "is_email_verified",
        "is_staff",
        "is_active",
        "date_joined",
    )
    list_filter = ("is_email_verified", "is_staff", "is_superuser", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-date_joined",)

    fieldsets = BaseUserAdmin.fieldsets + (
        ("Verification & Timestamps", {"fields": ("is_email_verified",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Verification", {"fields": ("email", "is_email_verified")}),
    )


class UserInterestInline(admin.TabularInline):
    model = UserInterest
    extra = 1


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "profession", "updated_at")
    list_filter = ("profession",)
    search_fields = ("user__username", "user__email", "full_name")
    inlines = [UserInterestInline]


@admin.register(UserInterest)
class UserInterestAdmin(admin.ModelAdmin):
    list_display = ("profile", "name", "created_at")
    search_fields = ("profile__user__username", "name")
