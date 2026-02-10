from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.core.paginator import Paginator
import json
import requests

from .models import Job, JobApplication, SavedJob, Employer, Candidate
from .serializers import JobSerializer, JobListSerializer


def home(request):
    """Home page with featured jobs"""
    return render(request, 'jobs/home.html')


def jobs_list(request):
    """Jobs listing page with search and filters"""
    return render(request, 'jobs/job_list.html')


def job_detail(request, job_id):
    """Individual job detail page"""
    job = get_object_or_404(Job, id=job_id)
    return render(request, 'jobs/job_detail.html', {'job': job})


@login_required
def candidate_dashboard(request):
    """Candidate dashboard"""
    if not hasattr(request.user, 'candidate_profile'):
        messages.error(request, 'Access denied. Candidate profile required.')
        return redirect('home')
    
    candidate = request.user.candidate_profile
    applications = JobApplication.objects.filter(candidate=candidate).select_related('job')
    saved_jobs = SavedJob.objects.filter(candidate=candidate).select_related('job')
    
    context = {
        'applications': applications,
        'saved_jobs': saved_jobs,
    }
    return render(request, 'jobs/candidate_dashboard.html', context)


@login_required
def employer_dashboard(request):
    """Employer dashboard"""
    if not hasattr(request.user, 'employer_profile'):
        messages.error(request, 'Access denied. Employer profile required.')
        return redirect('home')
    
    employer = request.user.employer_profile
    jobs = Job.objects.filter(employer=employer).order_by('-posted_at')
    applications = JobApplication.objects.filter(job__employer=employer).select_related('job', 'candidate__user')
    
    context = {
        'jobs': jobs,
        'applications': applications,
    }
    
    return render(request, 'jobs/employer_dashboard.html', context)


@login_required
def post_job(request):
    """Post a new job"""
    if not hasattr(request.user, 'employer_profile'):
        messages.error(request, 'Access denied. Employer profile required.')
        return redirect('home')
    
    if request.method == 'POST':
        try:
            job = Job.objects.create(
                employer=request.user.employer_profile,
                title=request.POST.get('title'),
                description=request.POST.get('description'),
                requirements=request.POST.get('requirements'),
                responsibilities=request.POST.get('responsibilities'),
                benefits=request.POST.get('benefits'),
                salary_min=request.POST.get('salary_min') or None,
                salary_max=request.POST.get('salary_max') or None,
                location=request.POST.get('location'),
                job_type=request.POST.get('job_type'),
                experience_level=request.POST.get('experience_level'),
                is_remote=request.POST.get('is_remote') == 'on',
                status='active'
            )
            
            messages.success(request, 'Job posted successfully!')
            return redirect('employer_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error posting job: {e}')
    
    return render(request, 'jobs/post_job.html')


@login_required
def my_applications(request):
    """View user's job applications"""
    if not hasattr(request.user, 'candidate_profile'):
        messages.warning(request, 'Only candidates can view their applications.')
        return redirect('home')
        
    applications = JobApplication.objects.filter(
        candidate=request.user.candidate_profile
    ).select_related('job', 'resume').order_by('-applied_at')
    
    return render(request, 'jobs/my_applications.html', {'applications': applications})


@login_required
def profile(request):
    """User profile page"""
    try:
        if hasattr(request.user, 'employer_profile'):
            response = requests.get(
                f'http://127.0.0.1:8000/api/employers/profile/',
                headers={'Authorization': f'Bearer {request.user.auth_token}' if hasattr(request.user, 'auth_token') else ''}
            )
            profile_data = response.json() if response.status_code == 200 else {}
            template = 'jobs/employer_profile.html'
            
        elif hasattr(request.user, 'candidate_profile'):
            response = requests.get(
                f'http://127.0.0.1:8000/api/candidates/profile/',
                headers={'Authorization': f'Bearer {request.user.auth_token}' if hasattr(request.user, 'auth_token') else ''}
            )
            profile_data = response.json() if response.status_code == 200 else {}
            template = 'jobs/candidate_profile.html'
            
        else:
            messages.error(request, 'Profile not found')
            return redirect('home')
        
        if request.method == 'POST':
            # Handle profile update
            profile_data.update(request.POST.dict())
            
            endpoint = 'employers/profile/' if hasattr(request.user, 'employer_profile') else 'candidates/profile/'
            
            response = requests.patch(
                f'http://127.0.0.1:8000/api/{endpoint}',
                json=profile_data,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {request.user.auth_token}' if hasattr(request.user, 'auth_token') else ''
                }
            )
            
            if response.status_code == 200:
                messages.success(request, 'Profile updated successfully!')
            else:
                messages.error(request, 'Failed to update profile')
        
        return render(request, template, {'profile': profile_data})
        
    except requests.RequestException:
        messages.error(request, 'Failed to load profile')
        return redirect('home')


def login_view(request):
    """Login view"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name}!')
            
            # Redirect based on user type
            if hasattr(user, 'employer_profile'):
                return redirect('employer_dashboard')
            elif hasattr(user, 'candidate_profile'):
                return redirect('candidate_dashboard')
            else:
                return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'jobs/login.html')


def register_view(request):
    """User registration view"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        user_type = request.POST.get('user_type')
        
        try:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Create profile based on user type
            if user_type == 'employer':
                Employer.objects.create(
                    user=user,
                    company_name=request.POST.get('company_name'),
                    contact_email=email,
                    location=request.POST.get('location', '')
                )
            else:
                Candidate.objects.create(
                    user=user,
                    first_name=first_name,
                    last_name=last_name,
                    location=request.POST.get('location', '')
                )
            
            messages.success(request, 'Registration successful! Please log in.')
            return redirect('login')
            
        except Exception as e:
            messages.error(request, 'Registration failed. Please try again.')
    
    return render(request, 'jobs/register.html')


@login_required
def logout_view(request):
    """Logout view"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('home')


def about(request):
    """About page"""
    return render(request, 'jobs/about.html')


def contact(request):
    """Contact page"""
    return render(request, 'jobs/contact.html')
