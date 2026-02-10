from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Event, EventCategory, Registration, EventFeedback
from datetime import datetime, timedelta


class EventForm(forms.ModelForm):
    """Form for creating and editing events"""

    class Meta:
        model = Event
        fields = [
            'title', 'category', 'short_description', 'description',
            'start_datetime', 'end_datetime', 'registration_start', 'registration_end',
            'venue_name', 'address', 'city', 'state', 'zip_code',
            'max_capacity', 'price', 'is_free',
            'contact_email', 'contact_phone', 'website_url', 'image',
            'status', 'requires_approval', 'is_featured'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter event title'
            }),
            'short_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Brief description for event cards (max 300 characters)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Detailed event description'
            }),
            'start_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_datetime': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'registration_start': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'registration_end': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'venue_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Venue or location name'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Full address'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City'
            }),
            'state': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'State'
            }),
            'zip_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ZIP Code'
            }),
            'max_capacity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Maximum number of attendees'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': '0.00'
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Contact email for inquiries'
            }),
            'contact_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Contact phone number'
            }),
            'website_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Event website URL (optional)'
            }),
            'image': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Event image URL (optional)'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'is_free': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'requires_approval': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_featured': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = EventCategory.objects.all()

        # Set default registration start to now
        if not self.instance.pk:
            self.fields['registration_start'].initial = timezone.now()
            # Set default status to published for new events
            self.fields['status'].initial = Event.PUBLISHED

    def clean(self):
        cleaned_data = super().clean()
        start_datetime = cleaned_data.get('start_datetime')
        end_datetime = cleaned_data.get('end_datetime')
        registration_start = cleaned_data.get('registration_start')
        registration_end = cleaned_data.get('registration_end')

        # Validate date/time relationships
        if start_datetime and end_datetime:
            if start_datetime >= end_datetime:
                raise ValidationError('Event start time must be before end time')

            if start_datetime <= timezone.now():
                raise ValidationError('Event start time must be in the future')

        if registration_start and registration_end:
            if registration_start >= registration_end:
                raise ValidationError('Registration start time must be before registration end time')

        if registration_end and start_datetime:
            if registration_end > start_datetime:
                raise ValidationError('Registration must end before the event starts')

        # Validate price and free status
        price = cleaned_data.get('price')
        is_free = cleaned_data.get('is_free')

        if is_free and price and price > 0:
            raise ValidationError('Free events cannot have a price greater than 0')

        if not is_free and (not price or price <= 0):
            raise ValidationError('Paid events must have a price greater than 0')

        return cleaned_data

    def save(self, commit=True):
        event = super().save(commit=False)

        # Auto-generate slug from title if not provided
        if not event.slug:
            from django.utils.text import slugify
            import uuid
            base_slug = slugify(event.title)
            event.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

            # Ensure uniqueness
            while Event.objects.filter(slug=event.slug).exists():
                event.slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

        if commit:
            event.save()
        return event


class RegistrationForm(forms.ModelForm):
    """Form for event registration"""

    class Meta:
        model = Registration
        fields = [
            'special_requirements',
            'emergency_contact_name',
            'emergency_contact_phone'
        ]
        widgets = {
            'special_requirements': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any special requirements (dietary restrictions, accessibility needs, etc.)'
            }),
            'emergency_contact_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Emergency contact name'
            }),
            'emergency_contact_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Emergency contact phone number'
            })
        }

    def __init__(self, *args, **kwargs):
        self.event = kwargs.pop('event', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Make emergency contact fields required for certain event types
        if self.event and self.event.category.name.lower() in ['sports', 'outdoor', 'adventure']:
            self.fields['emergency_contact_name'].required = True
            self.fields['emergency_contact_phone'].required = True

    def clean(self):
        cleaned_data = super().clean()

        # Additional validation can be added here based on event requirements
        if self.event and self.user:
            # Check if user is already registered
            existing_registration = Registration.objects.filter(
                event=self.event, user=self.user
            ).first()

            if existing_registration:
                raise ValidationError('You are already registered for this event')

        return cleaned_data


class EventFeedbackForm(forms.ModelForm):
    """Form for submitting event feedback"""

    class Meta:
        model = EventFeedback
        fields = [
            'overall_rating',
            'venue_rating',
            'organization_rating',
            'comments',
            'suggestions',
            'is_public'
        ]
        widgets = {
            'overall_rating': forms.Select(attrs={
                'class': 'form-control'
            }),
            'venue_rating': forms.Select(attrs={
                'class': 'form-control'
            }),
            'organization_rating': forms.Select(attrs={
                'class': 'form-control'
            }),
            'comments': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Share your thoughts about the event'
            }),
            'suggestions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any suggestions for improvement (optional)'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comments'].required = True


class EventSearchForm(forms.Form):
    """Form for searching and filtering events"""

    SORT_CHOICES = [
        ('start_datetime', 'Date (Earliest First)'),
        ('-start_datetime', 'Date (Latest First)'),
        ('title', 'Title (A-Z)'),
        ('-title', 'Title (Z-A)'),
        ('price', 'Price (Low to High)'),
        ('-price', 'Price (High to Low)'),
        ('-created_at', 'Recently Added')
    ]

    DATE_FILTER_CHOICES = [
        ('', 'Any Time'),
        ('today', 'Today'),
        ('tomorrow', 'Tomorrow'),
        ('this_week', 'This Week'),
        ('this_month', 'This Month')
    ]

    PRICE_FILTER_CHOICES = [
        ('', 'Any Price'),
        ('free', 'Free Events'),
        ('paid', 'Paid Events')
    ]

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search events...'
        })
    )

    category = forms.ModelChoiceField(
        queryset=EventCategory.objects.all(),
        required=False,
        empty_label='All Categories',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    date_filter = forms.ChoiceField(
        choices=DATE_FILTER_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    price_filter = forms.ChoiceField(
        choices=PRICE_FILTER_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial='start_datetime',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )


class EventCategoryForm(forms.ModelForm):
    """Form for creating/editing event categories"""

    class Meta:
        model = EventCategory
        fields = ['name', 'description', 'color']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Category name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Category description'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color',
                'title': 'Choose category color'
            })
        }

    def clean_name(self):
        name = self.cleaned_data['name']
        # Check for duplicate category names (case insensitive)
        existing = EventCategory.objects.filter(name__iexact=name)
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise ValidationError('A category with this name already exists')

        return name


class BulkRegistrationActionForm(forms.Form):
    """Form for bulk actions on registrations"""

    ACTION_CHOICES = [
        ('', 'Select Action'),
        ('confirm', 'Confirm Selected'),
        ('cancel', 'Cancel Selected'),
        ('waitlist', 'Move to Waitlist')
    ]

    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    registration_ids = forms.CharField(
        widget=forms.HiddenInput()
    )

    def clean_registration_ids(self):
        ids = self.cleaned_data['registration_ids']
        if not ids:
            raise ValidationError('No registrations selected')

        try:
            id_list = [int(id.strip()) for id in ids.split(',') if id.strip()]
            if not id_list:
                raise ValidationError('No valid registration IDs provided')
            return id_list
        except ValueError:
            raise ValidationError('Invalid registration IDs')


class UserProfileUpdateForm(forms.ModelForm):
    """Form for updating user profile information"""

    first_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name'
        })
    )

    last_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name'
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address'
        })
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial = self.user.last_name
            self.fields['email'].initial = self.user.email

    def save(self, commit=True):
        if self.user:
            self.user.first_name = self.cleaned_data['first_name']
            self.user.last_name = self.cleaned_data['last_name']
            self.user.email = self.cleaned_data['email']

            if commit:
                self.user.save()

            return self.user
        return super().save(commit)
