from django.db import models
from django.core.validators import URLValidator
from django.utils import timezone
import string
import random

class URL(models.Model):
    original_url = models.URLField(
        max_length=2048,
        validators=[URLValidator()],
        help_text="The original long URL to be shortened"
    )
    short_code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="The unique short code for the URL"
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text="When the URL was created"
    )
    click_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this short URL has been accessed"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this URL is active and can be accessed"
    )

    class Meta:
        verbose_name = "Shortened URL"
        verbose_name_plural = "Shortened URLs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.short_code} -> {self.original_url}"

    @classmethod
    def generate_short_code(cls, length=6):
        """Generate a unique short code"""
        characters = string.ascii_letters + string.digits
        while True:
            short_code = ''.join(random.choice(characters) for _ in range(length))
            if not cls.objects.filter(short_code=short_code).exists():
                return short_code

    def increment_click_count(self):
        """Increment the click count"""
        self.click_count += 1
        self.save(update_fields=['click_count'])

    @property
    def short_url(self):
        """Return the complete short URL"""
        return f"http://localhost:8000/{self.short_code}"

    def save(self, *args, **kwargs):
        """Generate short code if not provided"""
        if not self.short_code:
            self.short_code = self.generate_short_code()
        super().save(*args, **kwargs)
