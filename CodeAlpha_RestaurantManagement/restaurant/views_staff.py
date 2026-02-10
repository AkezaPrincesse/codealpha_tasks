"""
Staff views for restaurant management system
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count, Sum, F
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
import requests
from datetime import datetime, timedelta

from .models import Order, OrderItem, Reservation, Table, InventoryItem

def staff_login(request):
    """Staff login view"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            # Check if user is staff (not admin)
            if user.is_staff and not user.is_superuser:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name}!')
                return redirect('staff_dashboard')
            else:
                messages.error(request, 'Invalid credentials for staff access.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'restaurant/staff_login.html')

def staff_logout(request):
    """Staff logout view"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('staff_login')

@login_required
def staff_dashboard(request):
    """Staff dashboard with limited permissions"""
    # Ensure user is staff but not superuser
    if not request.user.is_staff or request.user.is_superuser:
        return redirect('staff_login')
    
    today = timezone.now().date()
    
    # Get pending orders with items
    pending_orders = Order.objects.filter(
        status='PENDING'
    ).select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Get preparing orders
    preparing_orders = Order.objects.filter(
        status='PREPARING'
    ).select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Get ready orders
    ready_orders = Order.objects.filter(
        status='READY'
    ).select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Get today's orders
    today_orders = Order.objects.filter(
        created_at__date=today
    ).select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Get today's reservations
    today_reservations = Reservation.objects.filter(
        reservation_date=today,
        status__in=['PENDING', 'CONFIRMED']
    ).order_by('reservation_time')
    
    # Get low stock items
    low_stock_items = list(InventoryItem.objects.filter(
        current_stock__lte=F('minimum_stock'),
        current_stock__gt=0
    ).order_by('name'))
    
    # Get all inventory items for usage recording
    inventory_items = list(InventoryItem.objects.all().order_by('name'))
    
    # Calculate order priority based on wait time and table
    def get_order_priority(order):
        wait_time = (timezone.now() - order.created_at).total_seconds() / 60  # minutes
        if wait_time > 20:
            return 'HIGH'
        elif wait_time > 10:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    # Add priority to pending orders
    pending_orders_with_priority = []
    for order in pending_orders:
        order.priority = get_order_priority(order)
        # Ensure items are properly loaded
        order.items_list = order.items.all()
        pending_orders_with_priority.append(order)
    
    # Sort by priority
    pending_orders_with_priority.sort(key=lambda x: {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}[x.priority])
    
    stats = {
        'orders': {
            'pending': pending_orders.count(),
            'preparing': preparing_orders.count(),
            'ready': ready_orders.count(),
            'today': today_orders.count()
        },
        'inventory': {
            'low_stock': len(low_stock_items)
        }
    }
    
    context = {
        'stats': stats,
        'pending_orders': pending_orders_with_priority[:5],  # Show top 5
        'today_reservations': today_reservations[:3],  # Show next 3
        'low_stock_items': low_stock_items[:5],  # Show top 5
        'inventory_items': inventory_items,
    }
    
    return render(request, 'restaurant/staff_dashboard.html', context)

@login_required
def staff_orders(request):
    """Staff orders view - can only update status, not edit/delete"""
    if not request.user.is_staff or request.user.is_superuser:
        return redirect('staff_login')
    
    # Get orders with status filter
    status = request.GET.get('status', 'pending')
    
    if status == 'pending':
        orders = Order.objects.filter(status='PENDING').select_related('table').prefetch_related('items__menu_item').order_by('created_at')
    elif status == 'preparing':
        orders = Order.objects.filter(status='PREPARING').select_related('table').prefetch_related('items__menu_item').order_by('created_at')
    elif status == 'ready':
        orders = Order.objects.filter(status='READY').select_related('table').prefetch_related('items__menu_item').order_by('created_at')
    elif status == 'served':
        orders = Order.objects.filter(status='SERVED').select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    else:
        orders = Order.objects.all().select_related('table').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Add priority to pending orders
    for order in orders:
        if order.status == 'PENDING':
            wait_time = (timezone.now() - order.created_at).total_seconds() / 60
            if wait_time > 20:
                order.priority = 'HIGH'
            elif wait_time > 10:
                order.priority = 'MEDIUM'
            else:
                order.priority = 'LOW'
        # Ensure items are properly loaded
        order.items_list = order.items.all()
    
    context = {
        'orders': orders,
        'current_status': status,
        'status_choices': ['pending', 'preparing', 'ready', 'served']
    }
    
    return render(request, 'restaurant/staff_orders.html', context)

@login_required
def staff_inventory(request):
    """Staff inventory view - can only record usage, not add/edit items"""
    if not request.user.is_staff or request.user.is_superuser:
        return redirect('staff_login')
    
    # Get inventory items
    inventory_items = InventoryItem.objects.all().order_by('name')
    
    # Separate by stock status
    in_stock = [item for item in inventory_items if item.stock_status == 'IN_STOCK']
    low_stock = [item for item in inventory_items if item.stock_status == 'LOW_STOCK']
    out_of_stock = [item for item in inventory_items if item.stock_status == 'OUT_OF_STOCK']
    
    context = {
        'inventory_items': inventory_items,
        'in_stock': in_stock,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
    }
    
    return render(request, 'restaurant/staff_inventory.html', context)

@login_required
def staff_reservations(request):
    """Staff reservations view - read only"""
    if not request.user.is_staff or request.user.is_superuser:
        return redirect('staff_login')
    
    # Get today's and upcoming reservations
    today = timezone.now().date()
    today_reservations = Reservation.objects.filter(
        reservation_date=today
    ).order_by('reservation_time')
    
    upcoming_reservations = Reservation.objects.filter(
        reservation_date__gt=today,
        reservation_date__lte=today + timedelta(days=7)
    ).order_by('reservation_date', 'reservation_time')
    
    context = {
        'today_reservations': today_reservations,
        'upcoming_reservations': upcoming_reservations,
    }
    
    return render(request, 'restaurant/staff_reservations.html', context)

# API endpoints for staff actions
@require_http_methods(["POST", "PUT"])
@csrf_exempt
def staff_update_order_status(request, order_id):
    """Update order status (staff only)"""
    if not request.user.is_staff or request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    try:
        data = json.loads(request.body)
        new_status = data.get('status')
        
        valid_statuses = ['PREPARING', 'READY', 'SERVED']
        if new_status not in valid_statuses:
            return JsonResponse({'error': 'Invalid status'}, status=400)
        
        order = Order.objects.get(id=order_id)
        order.status = new_status
        order.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Order status updated to {new_status}'
        })
        
    except Order.DoesNotExist:
        return JsonResponse({'error': 'Order not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def staff_record_inventory_usage(request):
    """Record inventory usage (staff only)"""
    if not request.user.is_staff or request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    try:
        data = json.loads(request.body)
        
        inventory_item = InventoryItem.objects.get(id=data['inventory_item_id'])
        quantity = data['quantity']
        reason = data.get('reason', 'Staff Usage')
        reference = data.get('reference', '')
        
        # Check if enough stock is available
        if inventory_item.current_stock < quantity:
            return JsonResponse({
                'error': f'Not enough stock. Available: {inventory_item.current_stock}, Requested: {quantity}'
            }, status=400)
        
        # Create stock movement
        from .models import StockMovement
        movement = StockMovement.objects.create(
            inventory_item=inventory_item,
            movement_type='USAGE',
            quantity=quantity,
            reason=reason,
            reference=reference,
            created_by=request.user
        )
        
        return JsonResponse({
            'success': True,
            'message': f'Usage recorded: {quantity} {inventory_item.unit} of {inventory_item.name}',
            'new_stock': inventory_item.current_stock
        })
        
    except InventoryItem.DoesNotExist:
        return JsonResponse({'error': 'Inventory item not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
