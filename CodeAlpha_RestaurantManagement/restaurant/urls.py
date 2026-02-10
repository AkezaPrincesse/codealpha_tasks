from django.urls import path
from . import views

app_name = 'restaurant'

urlpatterns = [
    # Category URLs
    path('categories/', views.categories, name='categories'),
    path('categories/<int:category_id>/', views.category_detail, name='category_detail'),
    
    # Menu Item URLs
    path('menu/', views.menu_items, name='menu_items'),
    path('menu/<int:item_id>/', views.menu_item_detail, name='menu_item_detail'),
    
    # Table URLs
    path('tables/', views.tables, name='tables'),
    path('tables/<int:table_id>/', views.table_detail, name='table_detail'),
    
    # Order URLs
    path('orders/', views.orders, name='orders'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    
    # Reservation URLs
    path('reservations/', views.reservations, name='reservations'),
    path('reservations/<int:reservation_id>/', views.reservation_detail, name='reservation_detail'),
    
    # Inventory URLs
    path('inventory/', views.inventory_items, name='inventory_items'),
    path('inventory/<int:item_id>/', views.inventory_item_detail, name='inventory_item_detail'),
    path('inventory/movement/', views.stock_movement, name='stock_movement'),
    
    # Dashboard URL
    path('dashboard/', views.dashboard_stats, name='dashboard_stats'),
]
