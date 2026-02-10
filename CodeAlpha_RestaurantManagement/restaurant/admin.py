from django.contrib import admin
from .models import (
    Category, MenuItem, InventoryItem, MenuItemIngredient,
    Table, Reservation, Order, OrderItem, StockMovement
)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_available', 'preparation_time', 'created_at')
    list_filter = ('category', 'is_available', 'created_at')
    search_fields = ('name', 'description')
    list_editable = ('is_available', 'price')
    ordering = ('name',)
    readonly_fields = ('created_at', 'updated_at')

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'current_stock', 'minimum_stock', 'unit', 'unit_cost', 'last_restocked')
    list_filter = ('unit', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)
    readonly_fields = ('created_at', 'last_restocked')

@admin.register(MenuItemIngredient)
class MenuItemIngredientAdmin(admin.ModelAdmin):
    list_display = ('menu_item', 'inventory_item', 'quantity_needed')
    list_filter = ('menu_item__category', 'inventory_item')
    search_fields = ('menu_item__name', 'inventory_item__name')
    raw_id_fields = ('menu_item', 'inventory_item')

@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'capacity', 'is_available', 'location', 'created_at')
    list_filter = ('is_available', 'location', 'created_at')
    search_fields = ('table_number', 'location')
    list_editable = ('is_available',)
    ordering = ('table_number',)

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'table', 'party_size', 'reservation_date', 'reservation_time', 'status', 'created_at')
    list_filter = ('status', 'reservation_date', 'table__location')
    search_fields = ('customer_name', 'customer_email', 'table__table_number')
    list_editable = ('status',)
    ordering = ('-reservation_date', '-reservation_time')
    date_hierarchy = 'reservation_date'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('table')

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity', 'unit_price', 'subtotal')
    list_filter = ('menu_item__category',)
    search_fields = ('order__order_number', 'menu_item__name')
    raw_id_fields = ('order', 'menu_item')
    readonly_fields = ('subtotal',)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ('subtotal',)
    fields = ('menu_item', 'quantity', 'unit_price', 'special_instructions', 'subtotal')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer_name', 'table', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'created_at', 'table__location')
    search_fields = ('order_number', 'customer_name', 'customer_email')
    list_editable = ('status',)
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    inlines = [OrderItemInline]
    readonly_fields = ('order_number', 'total_amount', 'created_at', 'updated_at')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('table')

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('inventory_item', 'movement_type', 'quantity', 'reason', 'reference', 'created_at', 'created_by')
    list_filter = ('movement_type', 'created_at', 'inventory_item')
    search_fields = ('inventory_item__name', 'reason', 'reference')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'created_by')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('inventory_item', 'created_by')
