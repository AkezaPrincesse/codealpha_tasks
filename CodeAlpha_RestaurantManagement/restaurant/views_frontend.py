from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
import requests
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count, Sum
import json
import requests
from datetime import datetime, timedelta

from .models import Category, MenuItem, Table, Reservation, Order, OrderItem, InventoryItem

# Admin access decorator - only allows superusers (admin)
def admin_only(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_superuser:
            messages.error(request, 'Access denied. Admin access required.')
            return redirect('staff_dashboard' if request.user.is_staff else 'login')
        return view_func(request, *args, **kwargs)
    return wrapper

# API helper function
def get_api_data(endpoint):
    """Get data from our own API"""
    try:
        response = requests.get(f'http://127.0.0.1:8000/api/restaurant/{endpoint}/')
        if response.status_code == 200:
            return response.json()
        return {}
    except:
        return {}

def customer_home(request):
    """Customer-facing home page"""
    # Get menu items for display
    menu_data = get_api_data('menu')
    menu_items = menu_data.get('menu_items', [])
    
    # Get available tables for display
    tables_data = get_api_data('tables/?available_only=true')
    tables = tables_data.get('tables', [])
    
    # Group menu items by category
    menu_by_category = {}
    for item in menu_items:
        category_id = item['category']['id']
        if category_id not in menu_by_category:
            menu_by_category[category_id] = {
                'category': item['category'],
                'items': []
            }
        menu_by_category[category_id]['items'].append(item)
    
    context = {
        'menu_by_category': menu_by_category.values(),
        'tables': tables,
        'available_tables_count': len(tables),
    }
    
    return render(request, 'restaurant/customer_home.html', context)

def home(request):
    """Home page - redirect to dashboard"""
    return redirect('dashboard')

def login_view(request):
    """Unified login view for admin and staff users"""
    if request.user.is_authenticated:
        # Redirect staff to staff dashboard, admin to admin dashboard
        if request.user.is_staff and not request.user.is_superuser:
            return redirect('staff_dashboard')
        else:
            return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            
            # Redirect staff to staff dashboard, admin to admin dashboard
            if user.is_staff and not user.is_superuser:
                return redirect('staff_dashboard')
            else:
                return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'restaurant/login.html')

def logout_view(request):
    """Logout view for admin users"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('login')

@admin_only
@login_required
def dashboard(request):
    """Dashboard view with statistics"""
    # Get dashboard statistics from API
    stats = get_api_data('dashboard')
    
    # If API call fails, get basic table stats directly
    if not stats or 'tables' not in stats:
        from .models import Table
        total_tables = Table.objects.count()
        available_tables = Table.objects.filter(is_available=True).count()
        stats = stats or {}
        stats['tables'] = {
            'total': total_tables,
            'available': available_tables,
            'occupied': total_tables - available_tables
        }
    
    # Get recent orders
    orders_data = get_api_data('orders')
    recent_orders = orders_data.get('orders', [])[:5]
    
    # Get today's reservations
    today = timezone.now().date().isoformat()
    reservations_data = get_api_data(f'reservations/?date={today}')
    today_reservations = reservations_data.get('reservations', [])
    
    # Get upcoming reservations (next 7 days)
    from datetime import timedelta
    next_week = (timezone.now().date() + timedelta(days=7)).isoformat()
    upcoming_data = get_api_data(f'reservations/?start_date={today}&end_date={next_week}')
    upcoming_reservations = upcoming_data.get('reservations', [])[:5]
    
    # Get low stock items
    inventory_data = get_api_data('inventory/?stock_status=low')
    low_stock_items = inventory_data.get('inventory_items', [])
    
    context = {
        'stats': stats,
        'recent_orders': recent_orders,
        'today_reservations': today_reservations,
        'upcoming_reservations': upcoming_reservations,
        'low_stock_items': low_stock_items,
    }
    
    return render(request, 'restaurant/dashboard.html', context)

@admin_only
@login_required
def menu(request):
    """Menu management page"""
    # Get categories and menu items
    categories_data = get_api_data('categories')
    menu_data = get_api_data('menu')
    
    categories = categories_data.get('categories', [])
    menu_items = menu_data.get('menu_items', [])
    
    # Group menu items by category
    menu_by_category = {}
    for item in menu_items:
        category_id = item['category']['id']
        if category_id not in menu_by_category:
            menu_by_category[category_id] = {
                'category': next((cat for cat in categories if cat['id'] == category_id), {}),
                'items': []
            }
        menu_by_category[category_id]['items'].append(item)
    
    context = {
        'menu_by_category': menu_by_category.values(),
        'categories': categories,
    }
    
    return render(request, 'restaurant/menu.html', context)

@admin_only
@login_required
def orders(request):
    """Orders management page"""
    # Get orders with optional filtering
    status = request.GET.get('status', '')
    date = request.GET.get('date', '')
    
    # Fetch orders directly from database
    orders_queryset = Order.objects.select_related('table', 'reservation').prefetch_related('items__menu_item').order_by('-created_at')
    
    # Apply filters
    if status:
        orders_queryset = orders_queryset.filter(status=status)
    if date:
        orders_queryset = orders_queryset.filter(created_at__date=date)
    
    # Convert to list of dicts
    orders_list = []
    for order in orders_queryset:
        order_dict = {
            'id': order.id,
            'order_number': order.order_number,
            'customer_name': order.customer_name,
            'customer_email': order.customer_email,
            'customer_phone': order.customer_phone,
            'table': {
                'id': order.table.id,
                'table_number': order.table.table_number
            } if order.table else None,
            'status': order.status,
            'total_amount': float(order.total_amount),
            'created_at': order.created_at.isoformat(),
            'updated_at': order.updated_at.isoformat() if order.updated_at else None,
            'special_instructions': order.special_instructions,
            'items': [
                {
                    'id': item.id,
                    'quantity': item.quantity,
                    'unit_price': float(item.unit_price),
                    'menu_item': {
                        'id': item.menu_item.id,
                        'name': item.menu_item.name,
                        'description': item.menu_item.description,
                        'price': float(item.menu_item.price)
                    }
                }
                for item in order.items.all()
            ]
        }
        orders_list.append(order_dict)
    
    # Get status choices for filter
    status_choices = ['PENDING', 'PREPARING', 'READY', 'SERVED', 'CANCELLED', 'COMPLETED']
    
    context = {
        'orders': orders_list,
        'status_choices': status_choices,
        'current_status': status,
        'current_date': date,
    }
    
    return render(request, 'restaurant/orders.html', context)

@admin_only
@login_required
def reservations(request):
    """Reservations management page"""
    # Get reservations with optional filtering
    status = request.GET.get('status', '')
    date = request.GET.get('date', '')
    
    # Fetch reservations directly from database
    reservations_queryset = Reservation.objects.select_related('table').order_by('reservation_date', 'reservation_time')
    
    # Apply filters
    if status:
        reservations_queryset = reservations_queryset.filter(status=status)
    if date:
        reservations_queryset = reservations_queryset.filter(reservation_date=date)
    
    # Convert to list of dicts
    reservations_list = []
    for reservation in reservations_queryset:
        reservation_dict = {
            'id': reservation.id,
            'customer_name': reservation.customer_name,
            'customer_email': reservation.customer_email,
            'customer_phone': reservation.customer_phone,
            'party_size': reservation.party_size,
            'reservation_date': reservation.reservation_date,
            'reservation_time': reservation.reservation_time,
            'status': reservation.status,
            'special_requests': reservation.special_requests,
            'created_at': reservation.created_at,
            'table': {
                'id': reservation.table.id,
                'table_number': reservation.table.table_number,
                'capacity': reservation.table.capacity
            } if reservation.table else None
        }
        reservations_list.append(reservation_dict)
    
    # Get status choices for filter
    status_choices = ['PENDING', 'CONFIRMED', 'CANCELLED', 'COMPLETED']
    
    # Get tables for new reservation form
    tables_queryset = Table.objects.filter(is_available=True).order_by('table_number')
    tables_list = []
    for table in tables_queryset:
        table_dict = {
            'id': table.id,
            'table_number': table.table_number,
            'capacity': table.capacity,
            'is_available': table.is_available
        }
        tables_list.append(table_dict)
    
    context = {
        'reservations': reservations_list,
        'status_choices': status_choices,
        'current_status': status,
        'current_date': date,
        'tables': tables_list,
    }
    
    return render(request, 'restaurant/reservations.html', context)

@admin_only
@login_required
def tables(request):
    """Tables management page"""
    # Get all tables directly from database
    from .models import Table
    
    tables_queryset = Table.objects.all().order_by('table_number')
    
    # Convert to list of dicts for template compatibility
    tables = []
    for table in tables_queryset:
        tables.append({
            'id': table.id,
            'table_number': table.table_number,
            'capacity': table.capacity,
            'location': table.location,
            'is_available': table.is_available,
            'created_at': table.created_at.isoformat(),
        })
    
    # Separate available and occupied tables
    available_tables = [t for t in tables if t['is_available']]
    occupied_tables = [t for t in tables if not t['is_available']]
    
    context = {
        'tables': tables,
        'available_tables': available_tables,
        'occupied_tables': occupied_tables,
    }
    
    return render(request, 'restaurant/tables.html', context)

@admin_only
@login_required
def inventory(request):
    """Inventory management page"""
    # Get inventory items directly from database
    from .models import InventoryItem
    
    inventory_queryset = InventoryItem.objects.all().order_by('name')
    
    # Convert to list of dicts for template compatibility
    inventory_items = []
    for item in inventory_queryset:
        inventory_items.append({
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'current_stock': item.current_stock,
            'minimum_stock': item.minimum_stock,
            'unit': item.unit,
            'unit_cost': float(item.unit_cost),
            'last_restocked': item.last_restocked.isoformat() if item.last_restocked else None,
            'created_at': item.created_at.isoformat() if item.created_at else None,
            'is_low_stock': item.is_low_stock,
            'stock_status': item.stock_status
        })
    
    # Separate by stock status
    in_stock = [item for item in inventory_items if item['stock_status'] == 'IN_STOCK']
    low_stock = [item for item in inventory_items if item['stock_status'] == 'LOW_STOCK']
    out_of_stock = [item for item in inventory_items if item['stock_status'] == 'OUT_OF_STOCK']
    
    context = {
        'inventory_items': inventory_items,
        'in_stock': in_stock,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
    }
    
    return render(request, 'restaurant/inventory.html', context)

# API endpoints for frontend forms
@require_http_methods(["POST"])
@csrf_exempt
def create_order(request):
    """Create new order via API"""
    try:
        data = json.loads(request.body)
        
        # Call our API to create order
        response = requests.post(
            'http://127.0.0.1:8000/api/restaurant/orders/',
            json=data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 201:
            return JsonResponse(response.json())
        else:
            return JsonResponse({'error': 'Failed to create order'}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def create_reservation(request):
    """Create new reservation via API"""
    try:
        data = json.loads(request.body)
        
        # Import the Reservation model directly
        from restaurant.models import Reservation, Table
        from django.utils import timezone
        from django.db import IntegrityError
        
        # Get an available table for the party size and date
        try:
            # Find tables that can accommodate the party size and are available on the reservation date
            available_tables = Table.objects.filter(
                capacity__gte=data['party_size'],
                is_available=True
            ).exclude(
                id__in=Reservation.objects.filter(
                    reservation_date=data['reservation_date']
                ).values_list('table_id', flat=True)
            ).order_by('capacity')  # Prefer smaller tables that fit the party
            
            if not available_tables:
                return JsonResponse({
                    'error': 'No available tables for the selected party size and date. Please choose a different date or contact us for larger groups.'
                }, status=400)
            
            table = available_tables.first()
            
        except Exception as e:
            return JsonResponse({'error': f'Error finding available table: {str(e)}'}, status=500)
        
        # Create the reservation
        try:
            reservation = Reservation.objects.create(
                customer_name=data['customer_name'],
                customer_email=data['customer_email'],
                customer_phone=data['customer_phone'],
                party_size=data['party_size'],
                reservation_date=data['reservation_date'],
                reservation_time=data['reservation_time'],
                special_requests=data.get('special_requests', ''),
                table=table,
                status='PENDING'
            )
            
            return JsonResponse({
                'id': reservation.id,
                'message': 'Reservation created successfully'
            })
            
        except IntegrityError as e:
            if 'UNIQUE constraint failed' in str(e):
                return JsonResponse({
                    'error': 'This table is already booked at the selected time. Please choose a different time or table.'
                }, status=400)
            else:
                return JsonResponse({
                    'error': 'Database constraint violation. Please check your reservation details.'
                }, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["PUT"])
@csrf_exempt
def update_order_status(request, order_id):
    """Update order status via API"""
    try:
        data = json.loads(request.body)
        
        response = requests.put(
            f'http://127.0.0.1:8000/api/restaurant/orders/{order_id}/',
            json=data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json())
        else:
            return JsonResponse({'error': 'Failed to update order'}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["PUT"])
@csrf_exempt
def update_reservation_status(request, reservation_id):
    """Update reservation status via API"""
    try:
        data = json.loads(request.body)
        
        response = requests.put(
            f'http://127.0.0.1:8000/api/restaurant/reservations/{reservation_id}/',
            json=data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json())
        else:
            return JsonResponse({'error': 'Failed to update reservation'}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@admin_only
@login_required
def staff_management(request):
    """Staff management page for admin users"""
    from django.contrib.auth.models import User
    
    # Get all staff users (is_staff=True, excluding superusers for clarity)
    staff_users = User.objects.filter(is_staff=True).order_by('username')
    
    # Separate regular staff and admins/superusers
    regular_staff = staff_users.filter(is_superuser=False)
    admin_users = staff_users.filter(is_superuser=True)
    
    context = {
        'staff_users': staff_users,
        'regular_staff': regular_staff,
        'admin_users': admin_users,
        'total_staff': staff_users.count(),
        'total_regular_staff': regular_staff.count(),
        'total_admin_users': admin_users.count(),
    }
    
    return render(request, 'restaurant/staff_management.html', context)

# Staff Management API endpoints
@require_http_methods(["POST"])
@csrf_exempt
def add_staff(request):
    """Add new staff member"""
    from django.contrib.auth.models import User
    
    try:
        # Handle both JSON and form data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            username = data.get('username')
            email = data.get('email')
            first_name = data.get('first_name', '')
            last_name = data.get('last_name', '')
            password = data.get('password', '')
            role = data.get('role')
        else:
            username = request.POST.get('username')
            email = request.POST.get('email')
            first_name = request.POST.get('first_name', '')
            last_name = request.POST.get('last_name', '')
            password = request.POST.get('password', '')
            role = request.POST.get('role')
        
        if not username or not email or not role:
            return JsonResponse({'error': 'Username, email, and role are required'}, status=400)
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            return JsonResponse({'error': 'Username already exists'}, status=400)
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=password if password else User.objects.make_random_password()
        )
        
        # Set staff status and role
        user.is_staff = True
        user.is_superuser = (role == 'admin')
        user.save()
        
        return JsonResponse({'success': f'Staff member {username} added successfully'}, status=201)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def edit_staff(request, user_id):
    """Edit staff member"""
    from django.contrib.auth.models import User
    
    try:
        user = User.objects.get(id=user_id)
        
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        password = request.POST.get('password', '')
        role = request.POST.get('role')
        is_active = request.POST.get('is_active') == 'true'
        
        # Update fields
        if username: user.username = username
        if email: user.email = email
        if first_name: user.first_name = first_name
        if last_name: user.last_name = last_name
        if password: user.set_password(password)
        if role is not None:
            user.is_superuser = (role == 'admin')
        user.is_active = is_active
        
        user.save()
        
        return JsonResponse({'success': f'Staff member {user.username} updated successfully'}, status=200)
        
    except User.DoesNotExist:
        return JsonResponse({'error': 'Staff member not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def toggle_staff_status(request, user_id):
    """Toggle staff active status"""
    from django.contrib.auth.models import User
    
    try:
        user = User.objects.get(id=user_id)
        is_active = request.POST.get('is_active') == 'true'
        user.is_active = is_active
        user.save()
        
        status = 'activated' if is_active else 'deactivated'
        return JsonResponse({'success': f'Staff member {user.username} {status} successfully'}, status=200)
        
    except User.DoesNotExist:
        return JsonResponse({'error': 'Staff member not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def delete_staff(request, user_id):
    """Delete staff member"""
    from django.contrib.auth.models import User
    
    try:
        user = User.objects.get(id=user_id)
        username = user.username
        user.delete()
        
        return JsonResponse({'success': f'Staff member {username} deleted successfully'}, status=200)
        
    except User.DoesNotExist:
        return JsonResponse({'error': 'Staff member not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
