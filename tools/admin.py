from django.contrib import admin

from .models import OnlineServicePrice


@admin.register(OnlineServicePrice)
class OnlineServicePriceAdmin(admin.ModelAdmin):
    list_display = (
        'vehicle_type',
        'service_type',
        'parts_price_min',
        'parts_price_max',
        'labor_price_min',
        'labor_price_max',
        'source_name',
        'last_synced_at',
        'is_active',
    )
    list_filter = ('vehicle_type', 'service_type', 'is_active')
    search_fields = ('source_name',)
    ordering = ('vehicle_type', 'service_type')
