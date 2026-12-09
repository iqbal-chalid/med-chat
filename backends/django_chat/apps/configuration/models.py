from django.db import models


class AppSetting(models.Model):
    key = models.CharField(
        max_length=100,
        unique=True,
    )
    value = models.JSONField(
        default=dict,
        blank=True,
    )
    category = models.CharField(
        max_length=50,
        default="general",
        db_index=True,
    )
    description = models.TextField(
        blank=True,
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "configuration_app_settings"
        ordering = ["category", "key"]
        verbose_name = "Application Setting"
        verbose_name_plural = "Application Settings"

    def __str__(self):
        return self.key


class LocalizedContent(models.Model):
    key = models.CharField(
        max_length=100,
        db_index=True,
    )
    language_code = models.CharField(
        max_length=10,
        db_index=True,
    )
    content = models.TextField()
    description = models.TextField(
        blank=True,
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "configuration_localized_contents"
        ordering = ["key", "language_code"]
        verbose_name = "Localized Content"
        verbose_name_plural = "Localized Contents"
        constraints = [
            models.UniqueConstraint(
                fields=["key", "language_code"],
                name="unique_localized_content_key_language",
            ),
        ]

    def __str__(self):
        return f"{self.key} ({self.language_code})"
