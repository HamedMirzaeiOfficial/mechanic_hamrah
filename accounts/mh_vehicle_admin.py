
from django.contrib import admin
from .models import CustomerVehicle


@admin.register(CustomerVehicle)
class CustomerVehicleAdmin(admin.ModelAdmin):
    list_display = ('plate', 'brand', 'model', 'owner', 'year', 'current_km', 'is_primary')
    list_filter = ('fuel_type', 'is_primary')
    search_fields = ('plate', 'brand', 'model', 'owner__phone')
