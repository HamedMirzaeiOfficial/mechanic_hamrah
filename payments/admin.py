from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'purpose', 'amount', 'status', 'authority', 'ref_id', 'created_at')
    list_filter = ('purpose', 'status', 'gateway')
    search_fields = ('authority', 'ref_id', 'user__phone', 'description')
    readonly_fields = ('created_at', 'updated_at', 'paid_at')
