from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.utils.decorators import method_decorator
from .models import Event, EventCategory, Registration, EventFeedback
from .forms import EventForm, RegistrationForm, EventFeedbackForm
import json
from datetime import datetime, timedelta


def home(request):
    """Homepage with featured events and quick stats"""
    # Get featured events
    featured_events = Event.objects.filter(
        status=Event.PUBLISHED,
        is_featured=True,
        start_datetime__gt=timezone.now()
    ).order_by('start_datetime')[:3]

    # Get upcoming events
    upcoming_events = Event.objects.filter(
        status=Event.PUBLISHED,
        start_datetime__gt=timezone.now()
    ).order_by('start_datetime')[:6]

    # Get event categories
    categories = EventCategory.objects.annotate(
        event_count=Count('events', filter=Q(events__status=Event.PUBLISHED))
    ).filter(event_count__gt=0)[:6]

    # Quick stats
    stats = {
        'total_events': Event.objects.filter(status=Event.PUBLISHED).count(),
        'upcoming_events': Event.objects.filter(
            status=Event.PUBLISHED,
            start_datetime__gt=timezone.now()
        ).count(),
        'categories_count': categories.count(),
        'total_registrations': Registration.objects.filter(status=Registration.CONFIRMED).count()
    }

    context = {
        'featured_events': featured_events,
        'upcoming_events': upcoming_events,
        'categories': categories,
        'stats': stats
    }
    return render(request, 'events/home.html', context)


class EventListView(ListView):
    """List all published events with filtering and search"""
    model = Event
    template_name = 'events/event_list.html'
    context_object_name = 'events'
    paginate_by = 12

    def get_queryset(self):
        queryset = Event.objects.filter(status=Event.PUBLISHED)

        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(venue_name__icontains=search_query) |
                Q(city__icontains=search_query)
            )

        # Category filter
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        # Date filter
        date_filter = self.request.GET.get('date')
        if date_filter == 'today':
            today = timezone.now().date()
            queryset = queryset.filter(start_datetime__date=today)
        elif date_filter == 'tomorrow':
            tomorrow = timezone.now().date() + timedelta(days=1)
            queryset = queryset.filter(start_datetime__date=tomorrow)
        elif date_filter == 'this_week':
            week_start = timezone.now().date()
            week_end = week_start + timedelta(days=7)
            queryset = queryset.filter(start_datetime__date__range=[week_start, week_end])
        elif date_filter == 'this_month':
            month_start = timezone.now().date().replace(day=1)
            next_month = month_start.replace(month=month_start.month + 1) if month_start.month < 12 else month_start.replace(year=month_start.year + 1, month=1)
            queryset = queryset.filter(start_datetime__date__range=[month_start, next_month])

        # Price filter
        price_filter = self.request.GET.get('price')
        if price_filter == 'free':
            queryset = queryset.filter(is_free=True)
        elif price_filter == 'paid':
            queryset = queryset.filter(is_free=False)

        # Sorting
        sort_by = self.request.GET.get('sort', 'start_datetime')
        if sort_by == 'title':
            queryset = queryset.order_by('title')
        elif sort_by == 'price':
            queryset = queryset.order_by('price')
        elif sort_by == 'created':
            queryset = queryset.order_by('-created_at')
        else:
            queryset = queryset.order_by('start_datetime')

        return queryset.select_related('category', 'organizer')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = EventCategory.objects.all()
        context['current_category'] = self.request.GET.get('category')
        context['current_search'] = self.request.GET.get('search', '')
        context['current_date_filter'] = self.request.GET.get('date', '')
        context['current_price_filter'] = self.request.GET.get('price', '')
        context['current_sort'] = self.request.GET.get('sort', 'start_datetime')
        return context


class EventDetailView(DetailView):
    """Event detail view with registration form"""
    model = Event
    template_name = 'events/event_detail.html'
    context_object_name = 'event'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Event.objects.filter(status=Event.PUBLISHED).select_related(
            'category', 'organizer', 'organizer__profile'
        ).prefetch_related('registrations')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.object

        # Check if user is registered
        user_registration = None
        can_register = False
        registration_message = ""

        if self.request.user.is_authenticated:
            user_registration = Registration.objects.filter(
                event=event, user=self.request.user
            ).first()
            can_register, registration_message = event.can_user_register(self.request.user)

        # Get recent feedback
        recent_feedback = EventFeedback.objects.filter(
            event=event, is_public=True
        ).select_related('user')[:5]

        # Calculate average ratings
        feedback_stats = EventFeedback.objects.filter(event=event).aggregate(
            avg_overall=Avg('overall_rating'),
            avg_venue=Avg('venue_rating'),
            avg_organization=Avg('organization_rating')
        )

        context.update({
            'user_registration': user_registration,
            'can_register': can_register,
            'registration_message': registration_message,
            'recent_feedback': recent_feedback,
            'feedback_stats': feedback_stats,
            'registration_form': RegistrationForm(event=event, user=self.request.user) if can_register else None,
        })
        return context


@login_required
def register_for_event(request, slug):
    """Handle event registration"""
    event = get_object_or_404(Event, slug=slug, status=Event.PUBLISHED)

    # Check if user can register
    can_register, message = event.can_user_register(request.user)
    if not can_register:
        messages.error(request, message)
        return redirect('events:event_detail', slug=slug)

    if request.method == 'POST':
        form = RegistrationForm(request.POST, event=event, user=request.user)
        if form.is_valid():
            registration = form.save(commit=False)
            registration.event = event
            registration.user = request.user
            registration.payment_amount = event.price

            # Auto-confirm if event doesn't require approval
            if not event.requires_approval:
                registration.status = Registration.CONFIRMED
                registration.confirmation_date = timezone.now()

            registration.save()

            if registration.status == Registration.CONFIRMED:
                messages.success(request, f'Successfully registered for {event.title}!')
            else:
                messages.info(request, f'Registration submitted for {event.title}. Awaiting approval.')

            return redirect('events:event_detail', slug=slug)

    else:
        form = RegistrationForm(event=event, user=request.user)

    return render(request, 'events/register.html', {
        'form': form,
        'event': event
    })


@login_required
def cancel_registration(request, slug):
    """Cancel event registration"""
    event = get_object_or_404(Event, slug=slug)
    registration = get_object_or_404(
        Registration, event=event, user=request.user
    )

    if registration.can_be_cancelled:
        registration.cancel_registration()
        messages.success(request, f'Registration cancelled for {event.title}')
    else:
        messages.error(request, 'Cannot cancel this registration')

    return redirect('events:event_detail', slug=slug)


@login_required
def my_events(request):
    """User's registered events and organized events"""
    # Get user's registrations
    registrations = Registration.objects.filter(
        user=request.user
    ).select_related('event').order_by('-registration_date')

    # Get user's organized events if they're an organizer
    organized_events = []
    if hasattr(request.user, 'profile') and request.user.profile.is_organizer:
        organized_events = Event.objects.filter(
            organizer=request.user
        ).order_by('-created_at')

    context = {
        'registrations': registrations,
        'organized_events': organized_events,
    }
    return render(request, 'events/my_events.html', context)


class EventCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Create new event (organizers only)"""
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    success_url = reverse_lazy('events:my_events')

    def test_func(self):
        return (hasattr(self.request.user, 'profile') and
                self.request.user.profile.is_organizer)

    def form_valid(self, form):
        form.instance.organizer = self.request.user
        messages.success(self.request, 'Event created successfully!')
        return super().form_valid(form)


class EventUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Update event (organizer only)"""
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def test_func(self):
        event = self.get_object()
        return event.organizer == self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Event updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('events:event_detail', kwargs={'slug': self.object.slug})


@login_required
def manage_registrations(request, slug):
    """Manage event registrations (organizer only)"""
    event = get_object_or_404(Event, slug=slug, organizer=request.user)

    registrations = Registration.objects.filter(event=event).select_related(
        'user', 'user__profile'
    ).order_by('-registration_date')

    # Handle bulk actions
    if request.method == 'POST':
        action = request.POST.get('action')
        registration_ids = request.POST.getlist('registration_ids')

        if action and registration_ids:
            registrations_to_update = Registration.objects.filter(
                id__in=registration_ids, event=event
            )

            if action == 'confirm':
                for reg in registrations_to_update:
                    if reg.can_be_confirmed:
                        reg.confirm_registration()
                messages.success(request, f'{len(registration_ids)} registrations confirmed')

            elif action == 'cancel':
                for reg in registrations_to_update:
                    if reg.can_be_cancelled:
                        reg.cancel_registration()
                messages.success(request, f'{len(registration_ids)} registrations cancelled')

    context = {
        'event': event,
        'registrations': registrations,
        'stats': {
            'total': registrations.count(),
            'confirmed': registrations.filter(status=Registration.CONFIRMED).count(),
            'pending': registrations.filter(status=Registration.PENDING).count(),
            'cancelled': registrations.filter(status=Registration.CANCELLED).count(),
        }
    }
    return render(request, 'events/manage_registrations.html', context)


@login_required
def submit_feedback(request, slug):
    """Submit event feedback"""
    event = get_object_or_404(Event, slug=slug)

    # Check if user attended the event
    registration = get_object_or_404(
        Registration, event=event, user=request.user, status=Registration.CONFIRMED
    )

    # Check if event is completed
    if not event.is_past:
        messages.error(request, 'You can only provide feedback after the event is completed')
        return redirect('events:event_detail', slug=slug)

    # Check if feedback already exists
    if hasattr(registration, 'feedback'):
        messages.info(request, 'You have already provided feedback for this event')
        return redirect('events:event_detail', slug=slug)

    if request.method == 'POST':
        form = EventFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.event = event
            feedback.user = request.user
            feedback.save()

            messages.success(request, 'Thank you for your feedback!')
            return redirect('events:event_detail', slug=slug)

    else:
        form = EventFeedbackForm()

    return render(request, 'events/feedback_form.html', {
        'form': form,
        'event': event
    })


# API Views for AJAX requests
@csrf_exempt
@require_http_methods(["GET"])
def api_event_stats(request):
    """API endpoint for event statistics"""
    stats = {
        'total_events': Event.objects.filter(status=Event.PUBLISHED).count(),
        'upcoming_events': Event.objects.filter(
            status=Event.PUBLISHED,
            start_datetime__gt=timezone.now()
        ).count(),
        'total_registrations': Registration.objects.filter(
            status=Registration.CONFIRMED
        ).count(),
        'categories_count': EventCategory.objects.count()
    }
    return JsonResponse({'success': True, 'data': stats})


@csrf_exempt
@require_http_methods(["GET"])
def api_event_search(request):
    """API endpoint for event search"""
    query = request.GET.get('q', '')
    category_id = request.GET.get('category')
    limit = min(int(request.GET.get('limit', 10)), 50)  # Max 50 results

    events = Event.objects.filter(status=Event.PUBLISHED)

    if query:
        events = events.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(venue_name__icontains=query)
        )

    if category_id:
        events = events.filter(category_id=category_id)

    events = events.select_related('category').order_by('start_datetime')[:limit]

    results = []
    for event in events:
        results.append({
            'id': event.id,
            'title': event.title,
            'slug': event.slug,
            'short_description': event.short_description,
            'start_datetime': event.start_datetime.isoformat(),
            'venue_name': event.venue_name,
            'city': event.city,
            'category': event.category.name,
            'price': str(event.price),
            'is_free': event.is_free,
            'available_spots': event.available_spots,
            'url': reverse('events:event_detail', kwargs={'slug': event.slug})
        })

    return JsonResponse({
        'success': True,
        'data': results,
        'count': len(results)
    })
