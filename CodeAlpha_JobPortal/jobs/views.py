from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django.http import HttpResponse
import os

from .models import (
    Employer, Candidate, Skill, Job, Resume, 
    JobApplication, SavedJob, Notification, JobView
)
from .serializers import (
    UserSerializer, EmployerSerializer, CandidateSerializer, SkillSerializer,
    JobSerializer, JobListSerializer, ResumeSerializer, JobApplicationSerializer,
    JobApplicationCreateSerializer, SavedJobSerializer, NotificationSerializer,
    JobSearchSerializer
)


class SkillViewSet(viewsets.ModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    permission_classes = [AllowAny]


class EmployerViewSet(viewsets.ModelViewSet):
    queryset = Employer.objects.all()
    serializer_class = EmployerSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.action == 'list':
            # Only return own profile for list
            return Employer.objects.filter(user=self.request.user)
        return Employer.objects.all()
    
    @action(detail=False, methods=['get', 'patch'])
    def profile(self, request):
        """Get or update current user's employer profile"""
        try:
            employer = request.user.employer_profile
            if request.method == 'PATCH':
                serializer = EmployerSerializer(employer, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(serializer.data)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            else:
                serializer = EmployerSerializer(employer)
                return Response(serializer.data)
        except Employer.DoesNotExist:
            return Response({'error': 'Employer profile not found'}, status=status.HTTP_404_NOT_FOUND)


class CandidateViewSet(viewsets.ModelViewSet):
    queryset = Candidate.objects.all()
    serializer_class = CandidateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.action == 'list':
            # Only return own profile for list
            return Candidate.objects.filter(user=self.request.user)
        return Candidate.objects.all()
    
    @action(detail=False, methods=['get', 'patch'])
    def profile(self, request):
        """Get or update current user's candidate profile"""
        try:
            candidate = request.user.candidate_profile
            if request.method == 'PATCH':
                serializer = CandidateSerializer(candidate, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(serializer.data)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            else:
                serializer = CandidateSerializer(candidate)
                return Response(serializer.data)
        except Candidate.DoesNotExist:
            return Response({'error': 'Candidate profile not found'}, status=status.HTTP_404_NOT_FOUND)


class JobViewSet(viewsets.ModelViewSet):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['job_type', 'experience_level', 'is_remote', 'status']
    search_fields = ['title', 'description', 'requirements', 'location']
    ordering_fields = ['created_at', 'posted_at', 'salary_min', 'views_count']
    ordering = ['-posted_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return JobListSerializer
        return JobSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'create']:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        queryset = Job.objects.select_related('employer').prefetch_related('skills')
        
        # For public views, only show active jobs
        if self.action in ['list', 'retrieve']:
            queryset = queryset.filter(status='active')
        
        # Filter by featured jobs
        if self.request.query_params.get('featured'):
            queryset = queryset.filter(is_featured=True)
        
        return queryset
    
    def perform_create(self, serializer):
        # For demo purposes, if no user is authenticated, assign a default employer
        if self.request.user.is_authenticated:
            try:
                employer = self.request.user.employer_profile
            except Employer.DoesNotExist:
                # Create a default employer for the user if it doesn't exist
                employer = Employer.objects.create(
                    user=self.request.user,
                    company_name=f"{self.request.user.username}'s Company",
                    contact_email=self.request.user.email,
                    location="Remote"
                )
        else:
            # For demo purposes, use the first employer or create a default one
            employer, created = Employer.objects.get_or_create(
                user__username='techcompany',  # Use the demo employer
                defaults={
                    'user': User.objects.get(username='techcompany'),
                    'company_name': 'Demo Company',
                    'contact_email': 'demo@example.com',
                    'location': 'Remote'
                }
            )
        
        serializer.save(employer=employer)
    
    @action(detail=False, methods=['post'])
    def search(self, request):
        """Advanced job search"""
        serializer = JobSearchSerializer(data=request.data)
        if serializer.is_valid():
            search_data = serializer.validated_data
            queryset = Job.objects.filter(status='active')
            
            # Text search
            if search_data.get('query'):
                query = search_data['query']
                queryset = queryset.filter(
                    Q(title__icontains=query) |
                    Q(description__icontains=query) |
                    Q(requirements__icontains=query)
                )
            
            # Location filter
            if search_data.get('location'):
                queryset = queryset.filter(location__icontains=search_data['location'])
            
            # Job type filter
            if search_data.get('job_type'):
                queryset = queryset.filter(job_type=search_data['job_type'])
            
            # Experience level filter
            if search_data.get('experience_level'):
                queryset = queryset.filter(experience_level=search_data['experience_level'])
            
            # Skills filter
            if search_data.get('skills'):
                queryset = queryset.filter(skills__name__in=search_data['skills']).distinct()
            
            # Salary range filter
            if search_data.get('salary_min'):
                queryset = queryset.filter(salary_min__gte=search_data['salary_min'])
            if search_data.get('salary_max'):
                queryset = queryset.filter(salary_max__lte=search_data['salary_max'])
            
            # Remote filter
            if search_data.get('is_remote'):
                queryset = queryset.filter(is_remote=True)
            
            # Posted within filter
            if search_data.get('posted_within'):
                days = {'1day': 1, '1week': 7, '1month': 30}.get(search_data['posted_within'])
                if days:
                    cutoff_date = timezone.now() - timezone.timedelta(days=days)
                    queryset = queryset.filter(posted_at__gte=cutoff_date)
            
            # Serialize and return results
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = JobListSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = JobListSerializer(queryset, many=True)
            return Response(serializer.data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        """Track job view"""
        job = self.get_object()
        
        # Create view record
        JobView.objects.create(
            job=job,
            viewer_ip=request.META.get('REMOTE_ADDR'),
            viewer_user=request.user if request.user.is_authenticated else None
        )
        
        # Update view count
        job.views_count += 1
        job.save(update_fields=['views_count'])
        
        return Response({'views_count': job.views_count})
    
    @action(detail=True, methods=['get'])
    def applications(self, request, pk=None):
        """Get applications for this job (employer only)"""
        job = self.get_object()
        
        # Check if user is the employer
        if not hasattr(request.user, 'employer_profile') or request.user.employer_profile != job.employer:
            return Response({'error': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
        
        applications = job.applications.select_related('candidate', 'resume')
        serializer = JobApplicationSerializer(applications, many=True)
        return Response(serializer.data)


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [IsAuthenticated]
    queryset = Resume.objects.all()
    
    def get_queryset(self):
        return Resume.objects.filter(candidate=self.request.user.candidate_profile)
    
    def perform_create(self, serializer):
        candidate = self.request.user.candidate_profile
        
        # Handle file upload
        file = self.request.FILES.get('file')
        if file:
            serializer.save(
                candidate=candidate,
                file_name=file.name,
                file_size=file.size,
                file_type=file.content_type
            )
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """Set this resume as default"""
        resume = self.get_object()
        
        # Unset all other resumes for this candidate
        Resume.objects.filter(candidate=resume.candidate).update(is_default=False)
        
        # Set this as default
        resume.is_default = True
        resume.save()
        
        return Response({'status': 'Resume set as default'})


class JobApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = JobApplicationSerializer
    permission_classes = [IsAuthenticated]
    queryset = JobApplication.objects.all()
    
    def get_queryset(self):
        if hasattr(self.request.user, 'candidate_profile'):
            return JobApplication.objects.filter(candidate=self.request.user.candidate_profile)
        elif hasattr(self.request.user, 'employer_profile'):
            return JobApplication.objects.filter(job__employer=self.request.user.employer_profile)
        return JobApplication.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return JobApplicationCreateSerializer
        return JobApplicationSerializer
    
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update application status (employer only)"""
        application = self.get_object()
        
        # Check if user is the employer
        if not hasattr(request.user, 'employer_profile') or request.user.employer_profile != application.job.employer:
            return Response({'error': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)
        
        new_status = request.data.get('status')
        if new_status not in dict(JobApplication.STATUS_CHOICES):
            return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
        
        application.status = new_status
        application.employer_notes = request.data.get('employer_notes', application.employer_notes)
        application.save()
        
        # Create notification for candidate
        Notification.objects.create(
            recipient_user=application.candidate.user,
            notification_type='application_status',
            title=f'Application Status Updated',
            message=f'Your application for {application.job.title} has been updated to: {application.get_status_display()}',
            related_job=application.job,
            related_application=application
        )
        
        serializer = JobApplicationSerializer(application)
        return Response(serializer.data)


class SavedJobViewSet(viewsets.ModelViewSet):
    serializer_class = SavedJobSerializer
    permission_classes = [IsAuthenticated]
    queryset = SavedJob.objects.all()
    
    def get_queryset(self):
        return SavedJob.objects.filter(candidate=self.request.user.candidate_profile)
    
    def perform_create(self, serializer):
        candidate = self.request.user.candidate_profile
        serializer.save(candidate=candidate)


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    queryset = Notification.objects.all()
    
    def get_queryset(self):
        return Notification.objects.filter(recipient_user=self.request.user).order_by('-created_at')
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        Notification.objects.filter(recipient_user=request.user, is_read=False).update(is_read=True)
        return Response({'status': 'All notifications marked as read'})
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'status': 'Notification marked as read'})


class StatsViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    queryset = None  # Required for router
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get dashboard statistics"""
        user = request.user
        
        if hasattr(user, 'employer_profile'):
            # Employer stats
            employer = user.employer_profile
            jobs = Job.objects.filter(employer=employer)
            active_jobs = jobs.filter(status='active').count()
            total_applications = JobApplication.objects.filter(job__employer=employer).count()
            recent_applications = JobApplication.objects.filter(
                job__employer=employer,
                applied_at__gte=timezone.now() - timezone.timedelta(days=7)
            ).count()
            
            return Response({
                'active_jobs': active_jobs,
                'total_jobs': jobs.count(),
                'total_applications': total_applications,
                'recent_applications': recent_applications,
                'profile_completion': self._calculate_employer_completion(employer)
            })
        
        elif hasattr(user, 'candidate_profile'):
            # Candidate stats
            candidate = user.candidate_profile
            applications = JobApplication.objects.filter(candidate=candidate)
            saved_jobs = SavedJob.objects.filter(candidate=candidate).count()
            
            return Response({
                'total_applications': applications.count(),
                'pending_applications': applications.filter(status='pending').count(),
                'interview_scheduled': applications.filter(status='interview_scheduled').count(),
                'saved_jobs': saved_jobs,
                'profile_completion': self._calculate_candidate_completion(candidate)
            })
        
        return Response({'error': 'Invalid user type'}, status=status.HTTP_400_BAD_REQUEST)
    
    def _calculate_employer_completion(self, employer):
        """Calculate employer profile completion percentage"""
        fields = [
            employer.company_name,
            employer.company_description,
            employer.company_website,
            employer.industry,
            employer.location,
            employer.contact_email
        ]
        completed = sum(1 for field in fields if field)
        return int((completed / len(fields)) * 100)
    
    def _calculate_candidate_completion(self, candidate):
        """Calculate candidate profile completion percentage"""
        fields = [
            candidate.first_name,
            candidate.last_name,
            candidate.bio,
            candidate.location,
            candidate.phone,
            candidate.years_of_experience >= 0
        ]
        completed = sum(1 for field in fields if field)
        return int((completed / len(fields)) * 100)
