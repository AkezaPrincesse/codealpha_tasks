from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.forms import UserCreationForm, PasswordResetForm
from django.contrib.auth.views import PasswordResetView
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import UserProfile
from .forms import UserProfileForm, CustomUserCreationForm
import json


class CustomPasswordResetForm(PasswordResetForm):
    def save(self, domain_override=None,
             subject_template_name='registration/password_reset_subject.txt',
             email_template_name='registration/custom_password_reset_email.html',
             use_https=False, token_generator=None, from_email=None,
             request=None, html_email_template_name=None,
             extra_email_context=None):
        """
        Override the save method to use the correct URL namespace
        """
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        from django.template import loader
        from django.core.mail import send_mail
        
        if not domain_override:
            current_site = getattr(request, 'site', None)
            if current_site:
                site_name = current_site.name
                domain = current_site.domain
            else:
                site_name = domain = request.get_host()
        else:
            site_name = domain = domain_override
            
        token_generator = token_generator or default_token_generator
        use_https = use_https or request.is_secure()
        
        for user in self.get_users(self.cleaned_data["email"]):
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = token_generator.make_token(user)
            
            # Build the context with the correct URL
            protocol = 'https' if use_https else 'http'
            context = {
                'email': user.email,
                'user': user,
                'uid': uid,
                'token': token,
                'protocol': protocol,
                'domain': domain,
                'site_name': site_name,
                'reset_url': f"{protocol}://{domain}/accounts/reset/{uid}/{token}/",
            }
            
            # Render the email
            subject = loader.render_to_string(subject_template_name, context)
            subject = ''.join(subject.splitlines())
            body = loader.render_to_string(email_template_name, context)
            
            # Send the email
            send_mail(
                subject,
                body,
                from_email,
                [user.email],
                html_message=loader.render_to_string(html_email_template_name, context) if html_email_template_name else None,
            )


class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    success_url = '/accounts/password-reset/done/'


def register_view(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('events:home')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! Please log in.')
            return redirect('accounts:login')
    else:
        form = CustomUserCreationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Custom login view"""
    if request.user.is_authenticated:
        return redirect('events:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        if username and password:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                next_url = request.GET.get('next', 'events:home')
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


@login_required
def profile_view(request):
    """User profile view"""
    profile = request.user.profile
    context = {
        'profile': profile,
        'events_organized': request.user.organized_events.count(),
        'events_attended': request.user.registrations.filter(status='confirmed').count(),
        'recent_registrations': request.user.registrations.select_related('event').order_by('-registration_date')[:5]
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def profile_edit_view(request):
    """Edit user profile"""
    profile = request.user.profile

    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=profile, user=request.user)

    return render(request, 'accounts/profile_edit.html', {'form': form})


@login_required
def become_organizer_view(request):
    """Request to become an event organizer"""
    if request.user.profile.is_organizer:
        messages.info(request, 'You are already an organizer!')
        return redirect('accounts:profile')

    if request.method == 'POST':
        # Simple approval process - in production, this would require admin approval
        profile = request.user.profile
        profile.is_organizer = True
        profile.organizer_verified = True  # Auto-verify for demo
        profile.save()

        messages.success(request, 'Congratulations! You are now an event organizer.')
        return redirect('accounts:profile')

    return render(request, 'accounts/become_organizer.html')


@login_required
def dashboard_view(request):
    """User dashboard with overview of activities"""
    user = request.user
    profile = user.profile

    # Get user's upcoming events
    from events.models import Registration
    upcoming_registrations = Registration.objects.filter(
        user=user,
        status='confirmed',
        event__start_datetime__gt=timezone.now()
    ).select_related('event').order_by('event__start_datetime')[:5]

    # Get organized events if user is organizer
    organized_events = []
    if profile.is_organizer:
        organized_events = user.organized_events.filter(
            status='published'
        ).order_by('-created_at')[:5]

    context = {
        'profile': profile,
        'upcoming_registrations': upcoming_registrations,
        'organized_events': organized_events,
        'stats': {
            'total_registrations': user.registrations.filter(status='confirmed').count(),
            'events_organized': user.organized_events.count() if profile.is_organizer else 0,
            'upcoming_events': upcoming_registrations.count(),
        }
    }

    return render(request, 'accounts/dashboard.html', context)


def logout_view(request):
    """Custom logout view that works with both GET and POST requests"""
    # Get user name before logout
    user_name = request.user.get_full_name() or request.user.username

    # Perform logout
    logout(request)

    # Add success message
    messages.success(request, f'Goodbye {user_name}! You have been successfully logged out.')

    # Redirect to home page
    return redirect('events:home')


# API Views
@csrf_exempt
@require_http_methods(["GET"])
def api_user_stats(request):
    """API endpoint for user statistics"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)

    user = request.user
    profile = user.profile

    stats = {
        'registrations_count': user.registrations.filter(status='confirmed').count(),
        'events_organized': user.organized_events.count() if profile.is_organizer else 0,
        'is_organizer': profile.is_organizer,
        'member_since': user.date_joined.isoformat(),
        'profile_complete': bool(profile.phone_number and profile.city)
    }

    return JsonResponse({'success': True, 'data': stats})
