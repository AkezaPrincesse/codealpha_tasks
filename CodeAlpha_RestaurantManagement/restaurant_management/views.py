from django.shortcuts import redirect
from django.http import JsonResponse

def home(request):
    """Redirect to API documentation or return API info"""
    if request.path == '/':
        # Return JSON response with API information
        return JsonResponse({
            "message": "Restaurant Management System API",
            "version": "1.0.0",
            "api_endpoints": {
                "categories": "/api/restaurant/categories/",
                "menu": "/api/restaurant/menu/",
                "tables": "/api/restaurant/tables/",
                "orders": "/api/restaurant/orders/",
                "reservations": "/api/restaurant/reservations/",
                "inventory": "/api/restaurant/inventory/",
                "dashboard": "/api/restaurant/dashboard/"
            },
            "admin_interface": "/admin/",
            "documentation": "See API_DOCUMENTATION.md for complete API reference"
        })
    return redirect('/api/restaurant/dashboard/')
