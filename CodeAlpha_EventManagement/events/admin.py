from django.contrib import admin
from .models import EventCategory, Event, Registration, EventFeedback

@admin.register(EventCategory)
class EventCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'color', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'name': ('name',)}

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'organizer', 'start_datetime', 'status', 'max_capacity', 'confirmed_registrations_count']
    list_filter = ['status', 'category', 'is_featured', 'is_free', 'start_datetime', 'created_at']
    search_fields = ['title', 'description', 'venue_name', 'city']
    readonly_fields = ['created_at', 'updated_at', 'slug']
    date_hierarchy = 'start_datetime'

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'category', 'organizer', 'short_description', 'description')
        }),
        ('Date & Time', {
            'fields': ('start_datetime', 'end_datetime', 'registration_start', 'registration_end')
        }),
        ('Location', {
            'fields': ('venue_name', 'address', 'city', 'state', 'zip_code')
        }),
        ('Capacity & Pricing', {
            'fields': ('max_capacity', 'price', 'is_free')
        }),
        ('Settings', {
            'fields': ('status', 'is_featured', 'requires_approval')
        }),
        ('Contact & Media', {
            'fields': ('contact_email', 'contact_phone', 'website_url', 'image')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ['user', 'event', 'status', 'registration_date', 'payment_status']
    list_filter = ['status', 'payment_status', 'registration_date', 'event__category']
    search_fields = ['user__username', 'user__email', 'event__title']
    readonly_fields = ['registration_date', 'confirmation_date', 'cancellation_date', 'confirmation_token']
    date_hierarchy = 'registration_date'

    fieldsets = (
        ('Registration Info', {
            'fields': ('event', 'user', 'status', 'registration_date', 'confirmation_date', 'cancellation_date')
        }),
        ('Additional Information', {
            'fields': ('special_requirements', 'emergency_contact_name', 'emergency_contact_phone')
        }),
        ('Payment', {
            'fields': ('payment_status', 'payment_amount', 'payment_reference')
        }),
        ('System', {
            'fields': ('confirmation_token',),
            'classes': ('collapse',)
        })
    )

@admin.register(EventFeedback)
class EventFeedbackAdmin(admin.ModelAdmin):
    list_display = ['event', 'user', 'overall_rating', 'venue_rating', 'organization_rating', 'average_rating', 'submitted_at', 'is_public']
    list_filter = ['overall_rating', 'venue_rating', 'organization_rating', 'is_public', 'submitted_at']
    search_fields = ['event__title', 'user__username', 'comments']
    readonly_fields = ['submitted_at', 'average_rating']
    date_hierarchy = 'submitted_at'
