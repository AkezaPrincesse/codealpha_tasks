from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.urls import reverse
import uuid

class EventCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#007bff', help_text='Hex color code')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Event Categories"
        ordering = ['name']

    def __str__(self):
        return self.name


class Event(models.Model):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'

    STATUS_CHOICES = [
        (DRAFT, 'Draft'),
        (PUBLISHED, 'Published'),
        (CANCELLED, 'Cancelled'),
        (COMPLETED, 'Completed'),
    ]

    # Basic Information
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField()
    short_description = models.CharField(max_length=300, help_text='Brief description for event cards')

    # Event Details
    category = models.ForeignKey(EventCategory, on_delete=models.CASCADE, related_name='events')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')

    # Date and Time
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    registration_start = models.DateTimeField(default=timezone.now)
    registration_end = models.DateTimeField()

    # Location
    venue_name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=50)
    zip_code = models.CharField(max_length=10)

    # Capacity and Pricing
    max_capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_free = models.BooleanField(default=True)

    # Status and Settings
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)
    is_featured = models.BooleanField(default=False)
    requires_approval = models.BooleanField(default=False)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Additional Fields
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True)
    website_url = models.URLField(blank=True)
    image = models.URLField(blank=True, help_text='Event image URL')

    class Meta:
        ordering = ['-start_datetime']
        indexes = [
            models.Index(fields=['status', 'start_datetime']),
            models.Index(fields=['category', 'status']),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('events:event_detail', kwargs={'slug': self.slug})

    @property
    def is_registration_open(self):
        now = timezone.now()
        return (self.registration_start <= now <= self.registration_end and
                self.status == self.PUBLISHED and
                self.available_spots > 0)

    @property
    def available_spots(self):
        return self.max_capacity - self.confirmed_registrations_count

    @property
    def confirmed_registrations_count(self):
        return self.registrations.filter(status=Registration.CONFIRMED).count()

    @property
    def total_registrations_count(self):
        return self.registrations.count()

    @property
    def is_upcoming(self):
        return self.start_datetime > timezone.now()

    @property
    def is_ongoing(self):
        now = timezone.now()
        return self.start_datetime <= now <= self.end_datetime

    @property
    def is_past(self):
        return self.end_datetime < timezone.now()

    def can_user_register(self, user):
        if not self.is_registration_open:
            return False, "Registration is not open"

        if self.available_spots <= 0:
            return False, "Event is full"

        if user.is_anonymous:
            return False, "Please login to register"

        existing_registration = self.registrations.filter(user=user).first()
        if existing_registration:
            return False, "You are already registered for this event"

        return True, "Can register"

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            import uuid
            base_slug = slugify(self.title)
            self.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

            # Ensure uniqueness
            while Event.objects.filter(slug=self.slug).exists():
                self.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

        super().save(*args, **kwargs)


class Registration(models.Model):
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    CANCELLED = 'cancelled'
    WAITLIST = 'waitlist'

    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (CONFIRMED, 'Confirmed'),
        (CANCELLED, 'Cancelled'),
        (WAITLIST, 'Waitlist'),
    ]

    # Core Fields
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)

    # Registration Details
    registration_date = models.DateTimeField(auto_now_add=True)
    confirmation_date = models.DateTimeField(null=True, blank=True)
    cancellation_date = models.DateTimeField(null=True, blank=True)

    # Additional Information
    special_requirements = models.TextField(blank=True, help_text='Dietary restrictions, accessibility needs, etc.')
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)

    # Payment Information (if applicable)
    payment_status = models.CharField(max_length=20, default='pending')
    payment_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    payment_reference = models.CharField(max_length=100, blank=True)

    # Unique identifier for confirmation emails
    confirmation_token = models.UUIDField(default=uuid.uuid4, unique=True)

    class Meta:
        unique_together = ['event', 'user']
        ordering = ['-registration_date']
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.status})"

    def confirm_registration(self):
        self.status = self.CONFIRMED
        self.confirmation_date = timezone.now()
        self.save()

    def cancel_registration(self):
        self.status = self.CANCELLED
        self.cancellation_date = timezone.now()
        self.save()

    @property
    def can_be_confirmed(self):
        return self.status == self.PENDING and self.event.available_spots > 0

    @property
    def can_be_cancelled(self):
        return self.status in [self.PENDING, self.CONFIRMED]


class EventFeedback(models.Model):
    RATING_CHOICES = [
        (1, '1 - Poor'),
        (2, '2 - Fair'),
        (3, '3 - Good'),
        (4, '4 - Very Good'),
        (5, '5 - Excellent'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='feedback')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_feedback')
    registration = models.OneToOneField(Registration, on_delete=models.CASCADE, related_name='feedback')

    # Feedback Details
    overall_rating = models.IntegerField(choices=RATING_CHOICES)
    venue_rating = models.IntegerField(choices=RATING_CHOICES)
    organization_rating = models.IntegerField(choices=RATING_CHOICES)

    # Comments
    comments = models.TextField(help_text='Share your thoughts about the event')
    suggestions = models.TextField(blank=True, help_text='Any suggestions for improvement')

    # Metadata
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_public = models.BooleanField(default=True, help_text='Allow others to see this feedback')

    class Meta:
        unique_together = ['event', 'user']
        ordering = ['-submitted_at']

    def __str__(self):
        return f"Feedback for {self.event.title} by {self.user.username}"

    @property
    def average_rating(self):
        return round((self.overall_rating + self.venue_rating + self.organization_rating) / 3, 1)
