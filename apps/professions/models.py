"""Profession model for Mr.CODE Portal."""

from django.db import models
from django.utils.text import slugify


class Profession(models.Model):
    """Represents a user's profession for personalized AI technology explanations."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "professions_profession"
        ordering = ["display_order", "name"]
        verbose_name = "Profession"
        verbose_name_plural = "Professions"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name
