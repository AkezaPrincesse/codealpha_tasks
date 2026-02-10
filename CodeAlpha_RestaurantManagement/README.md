# Restaurant Management System

A comprehensive Django-based restaurant management system that handles orders, tables, inventory, and reservations.

## ✅ Completed Features

### Core Functionality
- **Database Models**: Complete models for categories, menu items, tables, reservations, orders, and inventory
- **Menu Management**: Full CRUD operations for menu categories and items
- **Table Management**: Table creation, availability tracking, and capacity management
- **Order System**: Complete order management with status tracking and item management
- **Reservation System**: Table reservation booking with availability checking and conflict prevention
- **Inventory Management**: Stock tracking with low-stock alerts and movement tracking
- **Admin Interface**: Full Django admin integration with advanced features
- **Dashboard API**: Comprehensive statistics and analytics
- **RESTful APIs**: Complete API endpoints for all restaurant operations

### Advanced Features
- **Order Status Flow**: PENDING → PREPARING → READY → SERVED → COMPLETED
- **Reservation Management**: Time-based reservations with conflict detection
- **Inventory Auto-Update**: Stock levels automatically update with movements
- **Business Logic Validation**: Party size limits, availability checks, order cancellation rules
- **Analytics Dashboard**: Real-time statistics for orders, revenue, tables, and inventory
- **Search & Filtering**: Advanced filtering capabilities across all endpoints

## Database Models

### Core Models
- **Category**: Food categories for menu items
- **MenuItem**: Restaurant menu items with pricing and availability
- **Table**: Restaurant tables with capacity and location
- **InventoryItem**: Stock items with quantity tracking
- **MenuItemIngredient**: Links menu items to inventory requirements

### Transaction Models
- **Reservation**: Table reservations with status tracking
- **Order**: Customer orders with items and status
- **OrderItem**: Individual items within orders
- **StockMovement**: Inventory stock movement tracking

## API Endpoints

### Categories
- `GET /api/restaurant/categories/` - List all categories
- `POST /api/restaurant/categories/` - Create new category
- `GET /api/restaurant/categories/<id>/` - Get category details
- `PUT /api/restaurant/categories/<id>/` - Update category
- `DELETE /api/restaurant/categories/<id>/` - Delete category

### Menu Items
- `GET /api/restaurant/menu/` - List menu items (supports filtering)
- `POST /api/restaurant/menu/` - Create new menu item
- `GET /api/restaurant/menu/<id>/` - Get menu item details
- `PUT /api/restaurant/menu/<id>/` - Update menu item
- `DELETE /api/restaurant/menu/<id>/` - Delete menu item

### Tables
- `GET /api/restaurant/tables/` - List tables (supports filtering)
- `POST /api/restaurant/tables/` - Create new table
- `GET /api/restaurant/tables/<id>/` - Get table details
- `PUT /api/restaurant/tables/<id>/` - Update table
- `DELETE /api/restaurant/tables/<id>/` - Delete table

### Orders
- `GET /api/restaurant/orders/` - List orders (supports filtering by status, date, table)
- `POST /api/restaurant/orders/` - Create new order with items
- `GET /api/restaurant/orders/<id>/` - Get order details
- `PUT /api/restaurant/orders/<id>/` - Update order status
- `DELETE /api/restaurant/orders/<id>/` - Delete order (if cancellable)

### Reservations
- `GET /api/restaurant/reservations/` - List reservations (supports filtering)
- `POST /api/restaurant/reservations/` - Create new reservation
- `GET /api/restaurant/reservations/<id>/` - Get reservation details
- `PUT /api/restaurant/reservations/<id>/` - Update reservation
- `DELETE /api/restaurant/reservations/<id>/` - Delete reservation

### Inventory
- `GET /api/restaurant/inventory/` - List inventory items (supports stock status filtering)
- `POST /api/restaurant/inventory/` - Create new inventory item
- `GET /api/restaurant/inventory/<id>/` - Get inventory item details
- `PUT /api/restaurant/inventory/<id>/` - Update inventory item
- `DELETE /api/restaurant/inventory/<id>/` - Delete inventory item
- `POST /api/restaurant/inventory/movement/` - Create stock movement

### Dashboard
- `GET /api/restaurant/dashboard/` - Get comprehensive statistics and analytics

## Setup Instructions

### Prerequisites
- Python 3.8+
- Django 5.2+

### Installation
1. Clone the repository
2. Navigate to the project directory
3. Install dependencies:
   ```bash
   pip install django
   ```

### Database Setup
1. Run migrations:
   ```bash
   python manage.py migrate
   ```

2. Create sample data (optional):
   ```bash
   python seed_data_simple.py
   ```

### Running the Server
```bash
python manage.py runserver 8001
```

The API will be available at `http://127.0.0.1:8001/api/restaurant/`
The admin interface will be available at `http://127.0.0.1:8001/admin/`

## API Usage Examples

### Get All Categories
```bash
curl -X GET http://127.0.0.1:8001/api/restaurant/categories/
```

### Create New Order
```bash
curl -X POST http://127.0.0.1:8001/api/restaurant/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "table_id": 1,
    "items": [
      {
        "menu_item_id": 1,
        "quantity": 2,
        "special_instructions": "Extra cheese"
      }
    ]
  }'
```

### Create Reservation
```bash
curl -X POST http://127.0.0.1:8001/api/restaurant/reservations/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Jane Smith",
    "customer_email": "jane@example.com",
    "table_id": 3,
    "party_size": 4,
    "reservation_date": "2026-01-28",
    "reservation_time": "19:00"
  }'
```

### Get Dashboard Statistics
```bash
curl -X GET http://127.0.0.1:8001/api/restaurant/dashboard/
```

### Get Available Tables
```bash
curl -X GET "http://127.0.0.1:8001/api/restaurant/tables/?available_only=true&min_capacity=4"
```

### Add Stock Movement
```bash
curl -X POST http://127.0.0.1:8001/api/restaurant/inventory/movement/ \
  -H "Content-Type: application/json" \
  -d '{
    "inventory_item_id": 1,
    "movement_type": "IN",
    "quantity": 20,
    "reason": "Restocking supplies"
  }'
```

## Sample Data

The system includes a data seeding script that creates:
- 5 food categories (Appetizers, Main Courses, Desserts, Beverages, Soups & Salads)
- 15 inventory items with stock levels and tracking
- 10 restaurant tables with different capacities and locations
- Sample menu items with ingredient relationships

## Business Logic Features

### Order Management
- **Status Flow**: Orders follow a logical status progression
- **Cancellation Rules**: Orders can only be cancelled in PENDING or PREPARING status
- **Automatic Pricing**: Order totals are calculated automatically from items
- **Menu Item Availability**: Only available items can be added to orders

### Reservation System
- **Conflict Detection**: Prevents double bookings for same table/time
- **Capacity Validation**: Ensures party size fits table capacity
- **Status Management**: Complete reservation lifecycle tracking
- **Integration**: Reservations can be linked to orders

### Inventory Management
- **Stock Tracking**: Real-time stock level monitoring
- **Low Stock Alerts**: Automatic identification of low stock items
- **Movement History**: Complete audit trail of all stock movements
- **Auto-Update**: Stock levels update automatically with movements

### Table Management
- **Availability Tracking**: Real-time table availability status
- **Location Management**: Tables organized by location (Indoor, Patio, Outdoor)
- **Capacity Validation**: Ensures reservations fit table capacity
- **Integration**: Tables linked to both orders and reservations

## Admin Interface Features

### Advanced Management
- **Inline Editing**: Order items editable directly in order view
- **Bulk Operations**: Multiple item selection and actions
- **Advanced Filtering**: Filter by date, status, location, and more
- **Search Capabilities**: Full-text search across all major fields
- **Date Hierarchies**: Navigate by date for orders and reservations

### Reporting & Analytics
- **Dashboard Statistics**: Real-time metrics and KPIs
- **Order Analytics**: Status breakdowns and revenue tracking
- **Inventory Reports**: Stock levels and movement history
- **Reservation Analytics**: Booking patterns and utilization

## Technical Details

### Architecture
- **Django REST API**: JSON-based RESTful API design
- **Database**: SQLite (easily configurable for PostgreSQL/MySQL)
- **Model Relationships**: Proper foreign keys and many-to-many relationships
- **Input Validation**: Comprehensive validation and error handling

### Security
- **CSRF Protection**: Built-in Django CSRF protection
- **Input Validation**: SQL injection prevention through Django ORM
- **Error Handling**: Graceful error responses with proper HTTP status codes

### Performance
- **Query Optimization**: Efficient database queries with select_related/prefetch_related
- **JSON Serialization**: Optimized JSON response formatting
- **Database Indexing**: Proper indexing on foreign keys and search fields

## Documentation

- **API Documentation**: Complete API reference in `API_DOCUMENTATION.md`
- **Model Documentation**: Detailed model descriptions and relationships
- **Usage Examples**: Practical examples for all major operations
- **Error Handling**: Comprehensive error response documentation

## Future Enhancements

### Planned Features
- **User Authentication**: Role-based access control
- **Real-time Updates**: WebSocket integration for live updates
- **Payment Processing**: Integration with payment gateways
- **Mobile API**: Optimized endpoints for mobile applications
- **Advanced Reporting**: Custom reports and data export
- **Multi-restaurant**: Support for multiple restaurant locations

### Scalability
- **Database Optimization**: Advanced query optimization for large datasets
- **Caching**: Redis integration for improved performance
- **Load Balancing**: Support for horizontal scaling
- **API Rate Limiting**: Prevent abuse and ensure fair usage

## Support

For issues, questions, or contributions:
1. Check the API documentation
2. Review the error messages in API responses
3. Test with the provided examples
4. Use the admin interface for data management

---

**Restaurant Management System** - Complete restaurant operations solution built with Django.
