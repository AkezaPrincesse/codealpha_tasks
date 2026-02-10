from django.contrib import admin
from .models import (
    Employer, Candidate, Skill, Job, Resume, 
    JobApplication, SavedJob, Notification, JobView
)


@admin.register(Employer)
class EmployerAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'industry', 'location', 'is_verified', 'created_at']
    list_filter = ['industry', 'company_size', 'is_verified', 'created_at']
    search_fields = ['company_name', 'location', 'contact_email']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'location', 'years_of_experience', 'is_seeking_employment', 'created_at']
    list_filter = ['is_seeking_employment', 'years_of_experience', 'created_at']
    search_fields = ['first_name', 'last_name', 'location', 'current_job_title']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ['name', 'category']
    list_filter = ['category']
    search_fields = ['name', 'category']


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'employer', 'location', 'job_type', 'experience_level', 'status', 'is_featured', 'posted_at']
    list_filter = ['job_type', 'experience_level', 'status', 'is_remote', 'is_featured', 'posted_at']
    search_fields = ['title', 'description', 'location', 'employer__company_name']
    readonly_fields = ['id', 'views_count', 'created_at', 'updated_at']
    filter_horizontal = ['skills']
    
    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing existing object
            return self.readonly_fields
        return []


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ['candidate', 'file_name', 'file_size', 'file_type', 'is_default', 'uploaded_at']
    list_filter = ['file_type', 'is_default', 'uploaded_at']
    search_fields = ['candidate__first_name', 'candidate__last_name', 'file_name']
    readonly_fields = ['uploaded_at']


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ['candidate', 'job', 'status', 'applied_at', 'updated_at']
    list_filter = ['status', 'applied_at', 'updated_at']
    search_fields = ['candidate__first_name', 'candidate__last_name', 'job__title', 'job__employer__company_name']
    readonly_fields = ['id', 'applied_at', 'updated_at']


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ['candidate', 'job', 'saved_at']
    list_filter = ['saved_at']
    search_fields = ['candidate__first_name', 'candidate__last_name', 'job__title']
    readonly_fields = ['saved_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient_user', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['recipient_user__username', 'title', 'message']
    readonly_fields = ['created_at']


@admin.register(JobView)
class JobViewAdmin(admin.ModelAdmin):
    list_display = ['job', 'viewer_ip', 'viewer_user', 'viewed_at']
    list_filter = ['viewed_at']
    search_fields = ['job__title', 'viewer_ip', 'viewer_user__username']
    readonly_fields = ['viewed_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
