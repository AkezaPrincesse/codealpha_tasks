from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q, F, Sum, Count
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
import json
from datetime import datetime, timedelta
from .models import (
    Category, MenuItem, InventoryItem, MenuItemIngredient, 
    Table, Reservation, Order, OrderItem, StockMovement
)

# API Helper Functions
def json_response(data, status=200):
    """Helper function to create JSON responses"""
    return JsonResponse(data, status=status, encoder=DjangoJSONEncoder)

def validate_json_request(request):
    """Validate and parse JSON request body"""
    try:
        return json.loads(request.body)
    except json.JSONDecodeError:
        return None

# Category Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def categories(request):
    """Handle category listing and creation"""
    if request.method == 'GET':
        categories = Category.objects.all()
        data = [{
            'id': cat.id,
            'name': cat.name,
            'description': cat.description,
            'created_at': cat.created_at.isoformat(),
            'menu_items_count': cat.menu_items.count()
        } for cat in categories]
        return json_response({'categories': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            category = Category.objects.create(
                name=data['name'],
                description=data.get('description', '')
            )
            return json_response({
                'id': category.id,
                'name': category.name,
                'description': category.description,
                'created_at': category.created_at.isoformat()
            }, status=201)
        except (KeyError, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def category_detail(request, category_id):
    """Handle category detail operations"""
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'GET':
        data = {
            'id': category.id,
            'name': category.name,
            'description': category.description,
            'created_at': category.created_at.isoformat(),
            'menu_items': [{
                'id': item.id,
                'name': item.name,
                'price': float(item.price),
                'is_available': item.is_available
            } for item in category.menu_items.all()]
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            category.name = data.get('name', category.name)
            category.description = data.get('description', category.description)
            category.save()
            return json_response({
                'id': category.id,
                'name': category.name,
                'description': category.description
            })
        except ValidationError as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        category.delete()
        return json_response({'message': 'Category deleted successfully'})

# Menu Item Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def menu_items(request):
    """Handle menu item listing and creation"""
    if request.method == 'GET':
        items = MenuItem.objects.select_related('category').all()
        
        # Filter by category if provided
        category_id = request.GET.get('category')
        if category_id:
            items = items.filter(category_id=category_id)
        
        # Filter by availability if provided
        available_only = request.GET.get('available_only')
        if available_only == 'true':
            items = items.filter(is_available=True)
        
        data = [{
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'price': float(item.price),
            'category': {
                'id': item.category.id,
                'name': item.category.name
            },
            'is_available': item.is_available,
            'preparation_time': item.preparation_time,
            'image_url': item.image_url,
            'created_at': item.created_at.isoformat(),
            'updated_at': item.updated_at.isoformat()
        } for item in items]
        return json_response({'menu_items': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            category = get_object_or_404(Category, id=data['category_id'])
            menu_item = MenuItem.objects.create(
                name=data['name'],
                description=data['description'],
                price=data['price'],
                category=category,
                is_available=data.get('is_available', True),
                preparation_time=data.get('preparation_time', 15),
                image_url=data.get('image_url', '')
            )
            return json_response({
                'id': menu_item.id,
                'name': menu_item.name,
                'description': menu_item.description,
                'price': float(menu_item.price),
                'category': {
                    'id': menu_item.category.id,
                    'name': menu_item.category.name
                },
                'is_available': menu_item.is_available,
                'preparation_time': menu_item.preparation_time,
                'image_url': menu_item.image_url
            }, status=201)
        except (KeyError, ValidationError, Category.DoesNotExist) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def menu_item_detail(request, item_id):
    """Handle menu item detail operations"""
    item = get_object_or_404(MenuItem.objects.select_related('category'), id=item_id)
    
    if request.method == 'GET':
        # Include ingredients information
        ingredients = item.ingredients.select_related('inventory_item')
        data = {
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'price': float(item.price),
            'category': {
                'id': item.category.id,
                'name': item.category.name
            },
            'is_available': item.is_available,
            'preparation_time': item.preparation_time,
            'image_url': item.image_url,
            'ingredients': [{
                'id': ing.id,
                'inventory_item': {
                    'id': ing.inventory_item.id,
                    'name': ing.inventory_item.name,
                    'current_stock': ing.inventory_item.current_stock,
                    'unit': ing.inventory_item.unit
                },
                'quantity_needed': ing.quantity_needed
            } for ing in ingredients],
            'created_at': item.created_at.isoformat(),
            'updated_at': item.updated_at.isoformat()
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            if 'category_id' in data:
                item.category = get_object_or_404(Category, id=data['category_id'])
            
            item.name = data.get('name', item.name)
            item.description = data.get('description', item.description)
            item.price = data.get('price', item.price)
            item.is_available = data.get('is_available', item.is_available)
            item.preparation_time = data.get('preparation_time', item.preparation_time)
            item.image_url = data.get('image_url', item.image_url)
            item.save()
            
            return json_response({
                'id': item.id,
                'name': item.name,
                'description': item.description,
                'price': float(item.price),
                'category': {
                    'id': item.category.id,
                    'name': item.category.name
                },
                'is_available': item.is_available,
                'preparation_time': item.preparation_time,
                'image_url': item.image_url
            })
        except (KeyError, ValidationError, Category.DoesNotExist) as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        item.delete()
        return json_response({'message': 'Menu item deleted successfully'})

# Table Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def tables(request):
    """Handle table listing and creation"""
    if request.method == 'GET':
        tables = Table.objects.all()
        
        # Filter by availability if provided
        available_only = request.GET.get('available_only')
        if available_only == 'true':
            tables = tables.filter(is_available=True)
        
        # Filter by capacity if provided
        min_capacity = request.GET.get('min_capacity')
        if min_capacity:
            tables = tables.filter(capacity__gte=int(min_capacity))
        
        data = [{
            'id': table.id,
            'table_number': table.table_number,
            'capacity': table.capacity,
            'is_available': table.is_available,
            'location': table.location,
            'created_at': table.created_at.isoformat(),
            'current_reservations': table.reservations.filter(
                reservation_date=timezone.now().date(),
                status='CONFIRMED'
            ).count()
        } for table in tables]
        return json_response({'tables': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            table = Table.objects.create(
                table_number=data['table_number'],
                capacity=data['capacity'],
                is_available=data.get('is_available', True),
                location=data.get('location', '')
            )
            return json_response({
                'id': table.id,
                'table_number': table.table_number,
                'capacity': table.capacity,
                'is_available': table.is_available,
                'location': table.location
            }, status=201)
        except (KeyError, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def table_detail(request, table_id):
    """Handle table detail operations"""
    table = get_object_or_404(Table, id=table_id)
    
    if request.method == 'GET':
        # Include current and upcoming reservations
        today = timezone.now().date()
        reservations = table.reservations.filter(
            reservation_date__gte=today,
            status='CONFIRMED'
        ).order_by('reservation_date', 'reservation_time')
        
        data = {
            'id': table.id,
            'table_number': table.table_number,
            'capacity': table.capacity,
            'is_available': table.is_available,
            'location': table.location,
            'created_at': table.created_at.isoformat(),
            'upcoming_reservations': [{
                'id': res.id,
                'customer_name': res.customer_name,
                'party_size': res.party_size,
                'reservation_date': res.reservation_date.isoformat(),
                'reservation_time': res.reservation_time.isoformat(),
                'status': res.status
            } for res in reservations]
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            table.table_number = data.get('table_number', table.table_number)
            table.capacity = data.get('capacity', table.capacity)
            table.is_available = data.get('is_available', table.is_available)
            table.location = data.get('location', table.location)
            table.save()
            
            return json_response({
                'id': table.id,
                'table_number': table.table_number,
                'capacity': table.capacity,
                'is_available': table.is_available,
                'location': table.location
            })
        except ValidationError as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        table.delete()
        return json_response({'message': 'Table deleted successfully'})

# Order Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def orders(request):
    """Handle order listing and creation"""
    if request.method == 'GET':
        orders = Order.objects.select_related('table', 'reservation').prefetch_related('items__menu_item')
        
        # Filter by status if provided
        status = request.GET.get('status')
        if status:
            orders = orders.filter(status=status)
        
        # Filter by table if provided
        table_id = request.GET.get('table_id')
        if table_id:
            orders = orders.filter(table_id=table_id)
        
        # Filter by date if provided
        date = request.GET.get('date')
        if date:
            orders = orders.filter(created_at__date=date)
        
        data = [{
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
            'special_instructions': order.special_instructions,
            'created_at': order.created_at.isoformat(),
            'updated_at': order.updated_at.isoformat(),
            'items_count': order.items.count(),
            'can_be_cancelled': order.can_be_cancelled
        } for order in orders]
        return json_response({'orders': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            # Validate table if provided
            table = None
            if 'table_id' in data:
                table = get_object_or_404(Table, id=data['table_id'])
            
            # Create order
            order = Order.objects.create(
                customer_name=data.get('customer_name', ''),
                customer_email=data.get('customer_email', ''),
                customer_phone=data.get('customer_phone', ''),
                table=table,
                special_instructions=data.get('special_instructions', '')
            )
            
            # Add order items if provided
            if 'items' in data:
                for item_data in data['items']:
                    menu_item = get_object_or_404(MenuItem, id=item_data['menu_item_id'])
                    
                    # Check if menu item is available
                    if not menu_item.is_available:
                        return json_response({
                            'error': f'Menu item "{menu_item.name}" is not available'
                        }, status=400)
                    
                    OrderItem.objects.create(
                        order=order,
                        menu_item=menu_item,
                        quantity=item_data['quantity'],
                        special_instructions=item_data.get('special_instructions', '')
                    )
            
            # Calculate total
            order.calculate_total()
            
            return json_response({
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
                'special_instructions': order.special_instructions,
                'created_at': order.created_at.isoformat(),
                'items': [{
                    'id': item.id,
                    'menu_item': {
                        'id': item.menu_item.id,
                        'name': item.menu_item.name,
                        'price': float(item.menu_item.price)
                    },
                    'quantity': item.quantity,
                    'unit_price': float(item.unit_price),
                    'subtotal': float(item.subtotal),
                    'special_instructions': item.special_instructions
                } for item in order.items.all()]
            }, status=201)
            
        except (KeyError, MenuItem.DoesNotExist, Table.DoesNotExist) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def order_detail(request, order_id):
    """Handle order detail operations"""
    order = get_object_or_404(
        Order.objects.select_related('table', 'reservation').prefetch_related('items__menu_item'),
        id=order_id
    )
    
    if request.method == 'GET':
        data = {
            'id': order.id,
            'order_number': order.order_number,
            'customer_name': order.customer_name,
            'customer_email': order.customer_email,
            'customer_phone': order.customer_phone,
            'table': {
                'id': order.table.id,
                'table_number': order.table.table_number,
                'capacity': order.table.capacity
            } if order.table else None,
            'reservation': {
                'id': order.reservation.id,
                'customer_name': order.reservation.customer_name,
                'party_size': order.reservation.party_size
            } if order.reservation else None,
            'status': order.status,
            'total_amount': float(order.total_amount),
            'special_instructions': order.special_instructions,
            'created_at': order.created_at.isoformat(),
            'updated_at': order.updated_at.isoformat(),
            'can_be_cancelled': order.can_be_cancelled,
            'items': [{
                'id': item.id,
                'menu_item': {
                    'id': item.menu_item.id,
                    'name': item.menu_item.name,
                    'description': item.menu_item.description,
                    'price': float(item.menu_item.price),
                    'category': item.menu_item.category.name
                },
                'quantity': item.quantity,
                'unit_price': float(item.unit_price),
                'subtotal': float(item.subtotal),
                'special_instructions': item.special_instructions
            } for item in order.items.all()]
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            # Update order status
            if 'status' in data:
                new_status = data['status']
                valid_statuses = [choice[0] for choice in Order.STATUS_CHOICES]
                if new_status not in valid_statuses:
                    return json_response({'error': f'Invalid status. Must be one of: {valid_statuses}'}, status=400)
                
                # Check if order can be cancelled
                if new_status == 'CANCELLED' and not order.can_be_cancelled:
                    return json_response({'error': 'Order cannot be cancelled in current status'}, status=400)
                
                order.status = new_status
            
            # Update other fields
            order.customer_name = data.get('customer_name', order.customer_name)
            order.customer_email = data.get('customer_email', order.customer_email)
            order.customer_phone = data.get('customer_phone', order.customer_phone)
            order.special_instructions = data.get('special_instructions', order.special_instructions)
            
            # Update table if provided
            if 'table_id' in data:
                if data['table_id']:
                    order.table = get_object_or_404(Table, id=data['table_id'])
                else:
                    order.table = None
            
            order.save()
            
            return json_response({
                'id': order.id,
                'order_number': order.order_number,
                'status': order.status,
                'updated_at': order.updated_at.isoformat()
            })
            
        except (KeyError, Table.DoesNotExist, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        if not order.can_be_cancelled:
            return json_response({'error': 'Order cannot be deleted in current status'}, status=400)
        
        order.delete()
        return json_response({'message': 'Order deleted successfully'})

# Inventory Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def inventory_items(request):
    """Handle inventory item listing and creation"""
    if request.method == 'GET':
        items = InventoryItem.objects.all()
        
        # Filter by stock status if provided
        stock_status = request.GET.get('stock_status')
        if stock_status == 'low':
            items = items.filter(current_stock__lte=F('minimum_stock'))
        elif stock_status == 'out':
            items = items.filter(current_stock=0)
        
        data = [{
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'current_stock': item.current_stock,
            'minimum_stock': item.minimum_stock,
            'unit': item.unit,
            'unit_cost': float(item.unit_cost),
            'last_restocked': item.last_restocked.isoformat(),
            'created_at': item.created_at.isoformat(),
            'is_low_stock': item.is_low_stock,
            'stock_status': item.stock_status
        } for item in items]
        return json_response({'inventory_items': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            item = InventoryItem.objects.create(
                name=data['name'],
                description=data.get('description', ''),
                current_stock=data.get('current_stock', 0),
                minimum_stock=data.get('minimum_stock', 10),
                unit=data['unit'],
                unit_cost=data['unit_cost']
            )
            return json_response({
                'id': item.id,
                'name': item.name,
                'description': item.description,
                'current_stock': item.current_stock,
                'minimum_stock': item.minimum_stock,
                'unit': item.unit,
                'unit_cost': float(item.unit_cost),
                'stock_status': item.stock_status
            }, status=201)
        except (KeyError, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def inventory_item_detail(request, item_id):
    """Handle inventory item detail operations"""
    item = get_object_or_404(InventoryItem, id=item_id)
    
    if request.method == 'GET':
        # Include recent stock movements
        movements = item.movements.order_by('-created_at')[:10]
        data = {
            'id': item.id,
            'name': item.name,
            'description': item.description,
            'current_stock': item.current_stock,
            'minimum_stock': item.minimum_stock,
            'unit': item.unit,
            'unit_cost': float(item.unit_cost),
            'last_restocked': item.last_restocked.isoformat(),
            'created_at': item.created_at.isoformat(),
            'is_low_stock': item.is_low_stock,
            'stock_status': item.stock_status,
            'recent_movements': [{
                'id': movement.id,
                'movement_type': movement.movement_type,
                'quantity': movement.quantity,
                'reason': movement.reason,
                'reference': movement.reference,
                'created_at': movement.created_at.isoformat()
            } for movement in movements]
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            item.name = data.get('name', item.name)
            item.description = data.get('description', item.description)
            item.current_stock = data.get('current_stock', item.current_stock)
            item.minimum_stock = data.get('minimum_stock', item.minimum_stock)
            item.unit = data.get('unit', item.unit)
            item.unit_cost = data.get('unit_cost', item.unit_cost)
            
            # Handle last_restocked if provided
            if 'last_restocked' in data and data['last_restocked']:
                from datetime import datetime
                if isinstance(data['last_restocked'], str):
                    item.last_restocked = datetime.fromisoformat(data['last_restocked'].replace('Z', '+00:00'))
                else:
                    item.last_restocked = data['last_restocked']
            
            item.save()
            
            return json_response({
                'id': item.id,
                'name': item.name,
                'current_stock': item.current_stock,
                'minimum_stock': item.minimum_stock,
                'unit': item.unit,
                'unit_cost': float(item.unit_cost),
                'stock_status': item.stock_status,
                'last_restocked': item.last_restocked.isoformat() if item.last_restocked else None
            })
        except ValidationError as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        item.delete()
        return json_response({'message': 'Inventory item deleted successfully'})

@require_http_methods(["POST"])
@csrf_exempt
def stock_movement(request):
    """Handle stock movement creation"""
    data = validate_json_request(request)
    if not data:
        return json_response({'error': 'Invalid JSON'}, status=400)
    
    try:
        inventory_item = get_object_or_404(InventoryItem, id=data['inventory_item_id'])
        
        movement = StockMovement.objects.create(
            inventory_item=inventory_item,
            movement_type=data['movement_type'],
            quantity=data['quantity'],
            reason=data['reason'],
            reference=data.get('reference', ''),
            created_by=request.user if request.user.is_authenticated else None
        )
        
        return json_response({
            'id': movement.id,
            'inventory_item': {
                'id': inventory_item.id,
                'name': inventory_item.name
            },
            'movement_type': movement.movement_type,
            'quantity': movement.quantity,
            'reason': movement.reason,
            'reference': movement.reference,
            'created_at': movement.created_at.isoformat(),
            'new_stock_level': inventory_item.current_stock
        }, status=201)
        
    except (KeyError, InventoryItem.DoesNotExist, ValidationError) as e:
        return json_response({'error': str(e)}, status=400)

# Reservation Views
@require_http_methods(["GET", "POST"])
@csrf_exempt
def reservations(request):
    """Handle reservation listing and creation"""
    if request.method == 'GET':
        reservations = Reservation.objects.select_related('table')
        
        # Filter by status if provided
        status = request.GET.get('status')
        if status:
            reservations = reservations.filter(status=status)
        
        # Filter by date if provided
        date = request.GET.get('date')
        if date:
            reservations = reservations.filter(reservation_date=date)
        
        # Filter by table if provided
        table_id = request.GET.get('table_id')
        if table_id:
            reservations = reservations.filter(table_id=table_id)
        
        data = [{
            'id': res.id,
            'customer_name': res.customer_name,
            'customer_email': res.customer_email,
            'customer_phone': res.customer_phone,
            'table': {
                'id': res.table.id,
                'table_number': res.table.table_number,
                'capacity': res.table.capacity
            },
            'party_size': res.party_size,
            'reservation_date': res.reservation_date.isoformat(),
            'reservation_time': res.reservation_time.isoformat(),
            'status': res.status,
            'special_requests': res.special_requests,
            'created_at': res.created_at.isoformat(),
            'updated_at': res.updated_at.isoformat(),
            'is_past_due': res.is_past_due
        } for res in reservations]
        return json_response({'reservations': data})
    
    elif request.method == 'POST':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            table = get_object_or_404(Table, id=data['table_id'])
            
            # Check if party size fits table capacity
            if data['party_size'] > table.capacity:
                return json_response({
                    'error': f'Party size {data["party_size"]} exceeds table capacity {table.capacity}'
                }, status=400)
            
            # Check if table is available at requested time
            reservation_datetime = timezone.datetime.combine(
                timezone.datetime.strptime(data['reservation_date'], '%Y-%m-%d').date(),
                timezone.datetime.strptime(data['reservation_time'], '%H:%M').time()
            )
            
            # Check for existing reservations at the same time
            existing_reservations = Reservation.objects.filter(
                table=table,
                reservation_date=data['reservation_date'],
                reservation_time=data['reservation_time'],
                status='CONFIRMED'
            )
            
            if existing_reservations.exists():
                return json_response({
                    'error': 'Table is already reserved at this time'
                }, status=400)
            
            reservation = Reservation.objects.create(
                customer_name=data['customer_name'],
                customer_email=data['customer_email'],
                customer_phone=data['customer_phone'],
                table=table,
                party_size=data['party_size'],
                reservation_date=data['reservation_date'],
                reservation_time=data['reservation_time'],
                special_requests=data.get('special_requests', '')
            )
            
            return json_response({
                'id': reservation.id,
                'customer_name': reservation.customer_name,
                'customer_email': reservation.customer_email,
                'customer_phone': reservation.customer_phone,
                'table': {
                    'id': reservation.table.id,
                    'table_number': reservation.table.table_number,
                    'capacity': reservation.table.capacity
                },
                'party_size': reservation.party_size,
                'reservation_date': reservation.reservation_date.isoformat(),
                'reservation_time': reservation.reservation_time.isoformat(),
                'status': reservation.status,
                'special_requests': reservation.special_requests,
                'created_at': reservation.created_at.isoformat()
            }, status=201)
            
        except (KeyError, Table.DoesNotExist, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)

@require_http_methods(["GET", "PUT", "DELETE"])
@csrf_exempt
def reservation_detail(request, reservation_id):
    """Handle reservation detail operations"""
    reservation = get_object_or_404(
        Reservation.objects.select_related('table').prefetch_related('orders'),
        id=reservation_id
    )
    
    if request.method == 'GET':
        data = {
            'id': reservation.id,
            'customer_name': reservation.customer_name,
            'customer_email': reservation.customer_email,
            'customer_phone': reservation.customer_phone,
            'table': {
                'id': reservation.table.id,
                'table_number': reservation.table.table_number,
                'capacity': reservation.table.capacity,
                'location': reservation.table.location
            },
            'party_size': reservation.party_size,
            'reservation_date': reservation.reservation_date.isoformat(),
            'reservation_time': reservation.reservation_time.isoformat(),
            'status': reservation.status,
            'special_requests': reservation.special_requests,
            'created_at': reservation.created_at.isoformat(),
            'updated_at': reservation.updated_at.isoformat(),
            'is_past_due': reservation.is_past_due,
            'orders': [{
                'id': order.id,
                'order_number': order.order_number,
                'status': order.status,
                'total_amount': float(order.total_amount),
                'created_at': order.created_at.isoformat()
            } for order in reservation.orders.all()]
        }
        return json_response(data)
    
    elif request.method == 'PUT':
        data = validate_json_request(request)
        if not data:
            return json_response({'error': 'Invalid JSON'}, status=400)
        
        try:
            # Update status
            if 'status' in data:
                new_status = data['status']
                valid_statuses = [choice[0] for choice in Reservation.STATUS_CHOICES]
                if new_status not in valid_statuses:
                    return json_response({'error': f'Invalid status. Must be one of: {valid_statuses}'}, status=400)
                reservation.status = new_status
            
            # Update other fields
            reservation.customer_name = data.get('customer_name', reservation.customer_name)
            reservation.customer_email = data.get('customer_email', reservation.customer_email)
            reservation.customer_phone = data.get('customer_phone', reservation.customer_phone)
            reservation.party_size = data.get('party_size', reservation.party_size)
            reservation.special_requests = data.get('special_requests', reservation.special_requests)
            
            # Update table if provided
            if 'table_id' in data:
                reservation.table = get_object_or_404(Table, id=data['table_id'])
            
            reservation.save()
            
            return json_response({
                'id': reservation.id,
                'status': reservation.status,
                'updated_at': reservation.updated_at.isoformat()
            })
            
        except (KeyError, Table.DoesNotExist, ValidationError) as e:
            return json_response({'error': str(e)}, status=400)
    
    elif request.method == 'DELETE':
        reservation.delete()
        return json_response({'message': 'Reservation deleted successfully'})

# Dashboard/Stats View
@require_http_methods(["GET"])
@csrf_exempt
def dashboard_stats(request):
    """Provide dashboard statistics"""
    from django.db.models import Count, Sum, Q
    from datetime import date, timedelta
    
    today = date.today()
    week_ago = today - timedelta(days=7)
    
    # Order statistics
    total_orders = Order.objects.count()
    today_orders = Order.objects.filter(created_at__date=today).count()
    week_orders = Order.objects.filter(created_at__date__gte=week_ago).count()
    
    # Revenue statistics
    total_revenue = Order.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    today_revenue = Order.objects.filter(
        created_at__date=today
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    week_revenue = Order.objects.filter(
        created_at__date__gte=week_ago
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Order status breakdown
    order_status_stats = Order.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status')
    
    # Table statistics
    total_tables = Table.objects.count()
    available_tables = Table.objects.filter(is_available=True).count()
    
    # Reservation statistics
    today_reservations = Reservation.objects.filter(reservation_date=today).count()
    confirmed_reservations = Reservation.objects.filter(
        reservation_date=today,
        status='CONFIRMED'
    ).count()
    
    # Inventory statistics
    total_inventory_items = InventoryItem.objects.count()
    low_stock_items = InventoryItem.objects.filter(
        current_stock__lte=F('minimum_stock')
    ).count()
    out_of_stock_items = InventoryItem.objects.filter(current_stock=0).count()
    
    # Popular menu items
    popular_items = OrderItem.objects.values(
        'menu_item__name'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_orders=Count('order', distinct=True)
    ).order_by('-total_quantity')[:5]
    
    stats = {
        'orders': {
            'total': total_orders,
            'today': today_orders,
            'this_week': week_orders
        },
        'revenue': {
            'total': float(total_revenue),
            'today': float(today_revenue),
            'this_week': float(week_revenue)
        },
        'order_status_breakdown': list(order_status_stats),
        'tables': {
            'total': total_tables,
            'available': available_tables,
            'occupied': total_tables - available_tables
        },
        'reservations': {
            'today': today_reservations,
            'confirmed': confirmed_reservations
        },
        'inventory': {
            'total_items': total_inventory_items,
            'low_stock': low_stock_items,
            'out_of_stock': out_of_stock_items
        },
        'popular_menu_items': list(popular_items)
    }
    
    return json_response(stats)
