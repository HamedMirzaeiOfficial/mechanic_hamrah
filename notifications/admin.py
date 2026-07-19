from django.contrib import admin

from .models import FCMDeviceToken


@admin.register(FCMDeviceToken)
class FCMDeviceTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'platform', 'is_active', 'device_name', 'updated_at')
    list_filter = ('platform', 'is_active')
    search_fields = ('user__phone', 'token', 'device_name')
    readonly_fields = ('created_at', 'updated_at')
