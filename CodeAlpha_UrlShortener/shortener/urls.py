from django.urls import path
from . import views

app_name = 'shortener'

urlpatterns = [
    # Web interface
    path('', views.home, name='home'),

    # API endpoints
    path('api/urls/', views.CreateShortURLView.as_view(), name='create_url'),
    path('api/urls/list/', views.URLListView.as_view(), name='url_list'),
    path('api/urls/stats/', views.StatsView.as_view(), name='stats'),
    path('api/urls/<str:short_code>/', views.URLDetailView.as_view(), name='url_detail'),

    # Health check
    path('api/health/', views.health_check, name='health_check'),

    # Redirect route (must be last to catch all short codes)
    path('<str:short_code>/', views.redirect_url, name='redirect'),
]
