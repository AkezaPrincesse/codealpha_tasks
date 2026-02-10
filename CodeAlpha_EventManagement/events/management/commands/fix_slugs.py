from django.core.management.base import BaseCommand
from events.models import Event
from django.utils.text import slugify
import uuid

class Command(BaseCommand):
    help = 'Fix empty slugs for events'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Fixing empty slugs...'))

        events_without_slugs = Event.objects.filter(slug='')
        count = 0

        for event in events_without_slugs:
            if not event.slug:
                base_slug = slugify(event.title)
                event.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

                # Ensure uniqueness
                while Event.objects.filter(slug=event.slug).exists():
                    event.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

                event.save(update_fields=['slug'])
                count += 1
                self.stdout.write(f'Fixed slug for: {event.title} -> {event.slug}')

        self.stdout.write(self.style.SUCCESS(f'Fixed {count} empty slugs'))
