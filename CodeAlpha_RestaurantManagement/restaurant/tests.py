from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Category, MenuItem, Table, Order, Reservation, InventoryItem
import json
from datetime import date, time

class RestaurantTests(TestCase):
    def setUp(self):
        # Create test client
        self.client = Client()
        
        # Create users
        self.admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        self.staff_user = User.objects.create_user('staff', 'staff@example.com', 'staff123')
        self.staff_user.is_staff = True
        self.staff_user.save()
        
        # Create sample data
        self.category = Category.objects.create(name="Test Category")
        self.menu_item = MenuItem.objects.create(
            name="Test Item", 
            price=10.00, 
            category=self.category,
            is_available=True,
            preparation_time=15,
            image_url=""
        )
        self.table = Table.objects.create(
            table_number=1, 
            capacity=4, 
            is_available=True
        )
        self.inventory_item = InventoryItem.objects.create(
            name="Test Ingredient",
            current_stock=100,
            unit="kg",
            unit_cost=5.00
        )
        
        # Create an order
        self.order = Order.objects.create(
            table=self.table,
            status='PENDING',
            total_amount=20.00
        )

    def test_public_views(self):
        """Test public facing pages"""
        # Home page
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/customer_home.html')
        
        # Login page
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/login.html')

    def test_admin_access(self):
        """Test admin dashboard access"""
        # Anonymous user should be redirected
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, '/login/')
        
        # Staff user (non-admin) should be redirected to staff dashboard or denied?
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('dashboard'))
        # Based on views logic, staff might be redirected to staff dashboard
        # verify redirection to staff dashboard if staff logic exists
        self.assertRedirects(response, reverse('staff_dashboard'))
        
        # Admin user should access dashboard
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/dashboard.html')

    def test_admin_logout(self):
        """Test admin logout"""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_logout'))
        self.assertRedirects(response, reverse('login'))
        # Verify user is logged out
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, '/login/')

    def test_api_endpoints(self):
        """Test REST API endpoints"""
        # Categories
        response = self.client.get('/api/restaurant/categories/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('categories', data)
        self.assertEqual(len(data['categories']), 1)
        
        # Menu
        response = self.client.get('/api/restaurant/menu/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('menu_items', data)
        self.assertEqual(len(data['menu_items']), 1)
        
        # Tables
        response = self.client.get('/api/restaurant/tables/')
        self.assertEqual(response.status_code, 200)
        
    def test_order_creation(self):
        """Test creating an order via API"""
        payload = {
            "customer_name": "Test Customer",
            "table_id": self.table.id,
            "items": [
                {
                    "menu_item_id": self.menu_item.id,
                    "quantity": 2
                }
            ]
        }
        
        response = self.client.post(
            '/api/restaurant/orders/',
            json.dumps(payload),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['customer_name'], "Test Customer")
        self.assertEqual(Order.objects.count(), 2)  # 1 initial + 1 new

    def test_reservation_creation(self):
        """Test creating a reservation"""
        payload = {
            "customer_name": "Reservation Customer",
            "customer_email": "res@example.com",
            "party_size": 2,
            "reservation_date": str(date.today()),
            "reservation_time": "19:00",
            "customer_phone": "1234567890"
        }
        
        # Use the frontend helper API endpoint
        response = self.client.post(
            reverse('create_reservation'),
            json.dumps(payload),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 1)
        reservation = Reservation.objects.first()
        self.assertEqual(reservation.table, self.table)

    def test_orders_page_access(self):
        """Test access to orders page"""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('orders'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/orders.html')

    def test_staff_actions(self):
        """Test staff specific actions"""
        self.client.force_login(self.staff_user)
        
        # Staff dashboard
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Update order status
        payload = {"status": "PREPARING"}
        response = self.client.put(
            reverse('staff_update_order_status', args=[self.order.id]),
            json.dumps(payload),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'PREPARING')
