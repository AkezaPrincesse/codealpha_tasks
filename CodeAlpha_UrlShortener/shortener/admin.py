from django.contrib import admin
from .models import URL

@admin.register(URL)
class URLAdmin(admin.ModelAdmin):
    list_display = ['short_code', 'original_url', 'click_count', 'created_at', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['short_code', 'original_url']
    readonly_fields = ['created_at', 'click_count']
    list_editable = ['is_active']
    ordering = ['-created_at']

    def get_readonly_fields(self, request, obj=None):
        if obj:  # editing an existing object
            return self.readonly_fields + ['short_code']
        return self.readonly_fields
