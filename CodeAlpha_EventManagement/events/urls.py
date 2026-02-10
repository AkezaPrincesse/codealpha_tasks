from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    # Main pages
    path('', views.home, name='home'),
    path('events/', views.EventListView.as_view(), name='event_list'),
    path('events/<slug:slug>/', views.EventDetailView.as_view(), name='event_detail'),

    # Registration
    path('events/<slug:slug>/register/', views.register_for_event, name='register'),
    path('events/<slug:slug>/cancel-registration/', views.cancel_registration, name='cancel_registration'),
    path('events/<slug:slug>/feedback/', views.submit_feedback, name='submit_feedback'),

    # User dashboard
    path('my-events/', views.my_events, name='my_events'),

    # Event management (organizers)
    path('create-event/', views.EventCreateView.as_view(), name='create_event'),
    path('events/<slug:slug>/edit/', views.EventUpdateView.as_view(), name='edit_event'),
    path('events/<slug:slug>/registrations/', views.manage_registrations, name='manage_registrations'),

    # API endpoints
    path('api/stats/', views.api_event_stats, name='api_stats'),
    path('api/search/', views.api_event_search, name='api_search'),
]
