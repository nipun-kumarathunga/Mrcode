"""TechnologyUpdate model for Mr.CODE Portal."""

from django.db import models
from django.utils import timezone

from .utils import canonicalize_url


class TechnologyUpdate(models.Model):
    """Represents a collected technology article/update before and after publishing."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=300)
    short_summary = models.TextField(
        help_text="General summary of the technology update."
    )
    original_content = models.TextField(
        help_text="Original article text or detailed description."
    )
    source_name = models.CharField(max_length=150)
    original_source_url = models.URLField(max_length=1000)
    canonical_source_url = models.URLField(
        max_length=1000,
        unique=True,
        editable=False,
        help_text="Normalized canonical source URL used to prevent duplicates.",
    )
    published_date = models.DateTimeField(null=True, blank=True, db_index=True)
    category = models.CharField(max_length=100, db_index=True)
    image_url = models.URLField(max_length=1000, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "updates_technology_update"
        ordering = ["-published_date", "-created_at"]
        indexes = [
            models.Index(fields=["status", "-published_date"], name="idx_upd_stat_pub"),
            models.Index(fields=["status", "category"], name="idx_upd_stat_cat"),
        ]
        verbose_name = "Technology Update"
        verbose_name_plural = "Technology Updates"

    def save(self, *args, **kwargs):
        self.canonical_source_url = canonicalize_url(self.original_source_url)
        if self.status == self.Status.PUBLISHED and self.published_date is None:
            self.published_date = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title
