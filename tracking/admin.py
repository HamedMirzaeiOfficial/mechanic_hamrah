from django.contrib import admin

from .models import GpsProduct, GpsOrder, GpsDevice, GpsTelemetry


class GpsDeviceInline(admin.TabularInline):
    model = GpsDevice
    extra = 0
    readonly_fields = ('api_token',)


@admin.register(GpsProduct)
class GpsProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'monthly_fee', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(GpsOrder)
class GpsOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'product', 'quantity', 'status', 'total_price', 'created_at')
    list_filter = ('status', 'product')
    search_fields = ('user__phone', 'contact_phone', 'contact_name')
    inlines = [GpsDeviceInline]


@admin.register(GpsDevice)
class GpsDeviceAdmin(admin.ModelAdmin):
    list_display = ('imei', 'owner', 'status', 'vehicle_label', 'last_seen_at', 'last_odometer_km')
    list_filter = ('status',)
    search_fields = ('imei', 'serial_number', 'owner__phone', 'api_token')
    readonly_fields = ('api_token', 'last_latitude', 'last_longitude', 'last_seen_at')


@admin.register(GpsTelemetry)
class GpsTelemetryAdmin(admin.ModelAdmin):
    list_display = ('device', 'latitude', 'longitude', 'odometer_km', 'recorded_at')
    list_filter = ('device',)
    date_hierarchy = 'recorded_at'
