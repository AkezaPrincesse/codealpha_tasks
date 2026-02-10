from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import UserProfile

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = [
        'phone_number', 'date_of_birth', 'bio',
        'address', 'city', 'state', 'zip_code', 'country',
        'company', 'job_title', 'website',
        'linkedin_url', 'twitter_handle',
        'receive_email_notifications', 'receive_sms_notifications',
        'is_organizer', 'organizer_verified', 'organizer_rating'
    ]

class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'get_is_organizer']
    list_filter = BaseUserAdmin.list_filter + ('profile__is_organizer',)

    def get_is_organizer(self, obj):
        return obj.profile.is_organizer if hasattr(obj, 'profile') else False
    get_is_organizer.short_description = 'Is Organizer'
    get_is_organizer.boolean = True

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone_number', 'city', 'is_organizer', 'organizer_verified', 'created_at']
    list_filter = ['is_organizer', 'organizer_verified', 'country', 'created_at']
    search_fields = ['user__username', 'user__email', 'phone_number', 'company']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Personal Information', {
            'fields': ('phone_number', 'date_of_birth', 'bio')
        }),
        ('Address', {
            'fields': ('address', 'city', 'state', 'zip_code', 'country')
        }),
        ('Professional', {
            'fields': ('company', 'job_title', 'website')
        }),
        ('Social Media', {
            'fields': ('linkedin_url', 'twitter_handle')
        }),
        ('Preferences', {
            'fields': ('receive_email_notifications', 'receive_sms_notifications', 'preferred_event_categories')
        }),
        ('Organizer Status', {
            'fields': ('is_organizer', 'organizer_verified', 'organizer_rating')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    filter_horizontal = ['preferred_event_categories']

# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)
