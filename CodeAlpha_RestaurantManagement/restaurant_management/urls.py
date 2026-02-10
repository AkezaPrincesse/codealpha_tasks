"""
URL configuration for restaurant_management project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from . import views
from restaurant import views_frontend
from restaurant import views_staff
from restaurant import views_frontend_static

urlpatterns = [
    # Customer Interface
    path("", views_frontend.customer_home, name="home"),
    
    # Authentication - Unified Login
    path("login/", views_frontend.login_view, name="login"),
    path("admin/login/", views_frontend.login_view, name="admin_login"),
    path("admin/logout/", views_frontend.logout_view, name="admin_logout"),
    path("staff/login/", views_frontend.login_view, name="staff_login"),
    path("logout/", views_frontend.logout_view, name="logout"),
    
    # Admin Interface (Protected)
    path("admin/", views_frontend.dashboard, name="dashboard"),
    path("admin/menu/", views_frontend.menu, name="menu"),
    path("admin/orders/", views_frontend.orders, name="orders"),
    path("admin/reservations/", views_frontend.reservations, name="reservations"),
    path("admin/tables/", views_frontend.tables, name="tables"),
    path("admin/inventory/", views_frontend.inventory, name="inventory"),
    path("admin/staff/", views_frontend.staff_management, name="staff_management"),
    
    # Staff Management API endpoints
    path("api/admin/staff/add/", views_frontend.add_staff, name="add_staff"),
    path("api/admin/staff/<int:user_id>/edit/", views_frontend.edit_staff, name="edit_staff"),
    path("api/admin/staff/<int:user_id>/toggle-status/", views_frontend.toggle_staff_status, name="toggle_staff_status"),
    path("api/admin/staff/<int:user_id>/delete/", views_frontend.delete_staff, name="delete_staff"),
    
    # Staff Interface (Protected)
    path("staff/login/", views_staff.staff_login, name="staff_login"),
    path("staff/logout/", views_staff.staff_logout, name="staff_logout"),
    path("staff/", views_staff.staff_dashboard, name="staff_dashboard"),
    path("staff/orders/", views_staff.staff_orders, name="staff_orders"),
    path("staff/reservations/", views_staff.staff_reservations, name="staff_reservations"),
    path("staff/inventory/", views_staff.staff_inventory, name="staff_inventory"),
    
    # Staff API endpoints
    path("api/staff/orders/<int:order_id>/status/", views_staff.staff_update_order_status, name="staff_update_order_status"),
    path("api/staff/inventory/usage/", views_staff.staff_record_inventory_usage, name="staff_record_inventory_usage"),
    
    # API endpoints
    path("api/restaurant/", include("restaurant.urls")),
    path("api/orders/<int:order_id>/status/", views_frontend.update_order_status, name="update_order_status"),
    path("api/reservations/<int:reservation_id>/status/", views_frontend.update_reservation_status, name="update_reservation_status"),
    path("api/orders/create/", views_frontend.create_order, name="create_order"),
    path("api/reservations/create/", views_frontend.create_reservation, name="create_reservation"),
    
    # Django Admin
    path("django-admin/", admin.site.urls),
    
    # Static files
    path('static/', views_frontend_static.static_serve),
]
