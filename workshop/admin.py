from django.contrib import admin
from django.utils import timezone
from datetime import timedelta
from .models import (
    Workshop, WorkshopCustomer, Vehicle, Invoice, InvoiceItem, ServiceReminder,
    WorkshopReview, VehicleServicePlan, WorkshopAppointment, WorkshopSmsLog, WorkshopExpense,
    BusinessCategory, WorkshopSmsConfig, WorkshopCustomerSegment, WorkshopSmsSubscription,
)


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0


@admin.register(BusinessCategory)
class BusinessCategoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'ordering', 'is_active')
    list_editable = ('ordering', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('title', 'slug')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'phone', 'average_rating', 'review_count', 'is_featured', 'listing_tier')
    list_filter = ('categories', 'is_featured', 'listing_tier')
    search_fields = ('name', 'owner__username', 'phone')
    filter_horizontal = ('categories',)


@admin.register(WorkshopSmsConfig)
class WorkshopSmsConfigAdmin(admin.ModelAdmin):
    list_display = ('workshop', 'provider', 'is_enabled', 'sender_line', 'updated_at')
    list_filter = ('provider', 'is_enabled')


@admin.register(WorkshopSmsSubscription)
class WorkshopSmsSubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'workshop', 'plan_id', 'status', 'monthly_sms_limit', 'monthly_price',
        'paid_until', 'requested_at',
    )
    list_filter = ('status', 'plan_id')
    search_fields = ('workshop__name', 'payment_note')
    readonly_fields = ('requested_at', 'updated_at', 'activated_at')
    actions = ('activate_for_one_month', 'mark_expired', 'mark_cancelled')

    @admin.action(description='Activate selected subscriptions for 30 days')
    def activate_for_one_month(self, request, queryset):
        today = timezone.localdate()
        updated = queryset.update(
            status=WorkshopSmsSubscription.STATUS_ACTIVE,
            activated_at=timezone.now(),
            paid_until=today + timedelta(days=30),
        )
        self.message_user(request, f'{updated} subscription(s) activated.')

    @admin.action(description='Mark selected as expired')
    def mark_expired(self, request, queryset):
        updated = queryset.update(status=WorkshopSmsSubscription.STATUS_EXPIRED)
        self.message_user(request, f'{updated} subscription(s) marked expired.')

    @admin.action(description='Mark selected as cancelled')
    def mark_cancelled(self, request, queryset):
        updated = queryset.update(status=WorkshopSmsSubscription.STATUS_CANCELLED)
        self.message_user(request, f'{updated} subscription(s) cancelled.')


@admin.register(WorkshopCustomerSegment)
class WorkshopCustomerSegmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'workshop', 'color', 'created_at')
    list_filter = ('workshop',)
    search_fields = ('name',)


@admin.register(WorkshopCustomer)
class WorkshopCustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'workshop', 'is_active', 'created_at')
    list_filter = ('workshop', 'is_active')
    search_fields = ('full_name', 'phone')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('plate', 'brand', 'model', 'customer', 'current_km')
    search_fields = ('plate', 'brand', 'model', 'customer__full_name')


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'workshop')
    inlines = [InvoiceItemInline]


@admin.register(WorkshopExpense)
class WorkshopExpenseAdmin(admin.ModelAdmin):
    list_display = ('title', 'workshop', 'category', 'amount', 'expense_date', 'payment_method')
    list_filter = ('category', 'payment_method', 'workshop')
    search_fields = ('title', 'vendor', 'notes')


@admin.register(ServiceReminder)
class ServiceReminderAdmin(admin.ModelAdmin):
    list_display = ('title', 'customer', 'due_date', 'due_km', 'is_completed')
    list_filter = ('workshop', 'is_completed')


@admin.register(WorkshopReview)
class WorkshopReviewAdmin(admin.ModelAdmin):
    list_display = ('workshop', 'customer', 'rating', 'created_at')
    list_filter = ('rating', 'workshop')
    search_fields = ('workshop__name', 'customer__phone', 'comment')


@admin.register(VehicleServicePlan)
class VehicleServicePlanAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'service_type', 'next_due_km', 'next_due_date', 'is_active')
    list_filter = ('service_type', 'is_active')


@admin.register(WorkshopAppointment)
class WorkshopAppointmentAdmin(admin.ModelAdmin):
    list_display = ('workshop', 'customer', 'service_type', 'preferred_date', 'status', 'created_at')
    list_filter = ('status', 'service_type', 'workshop')
    search_fields = ('customer__phone', 'workshop__name', 'notes')


@admin.register(WorkshopSmsLog)
class WorkshopSmsLogAdmin(admin.ModelAdmin):
    list_display = ('workshop', 'phone', 'subject', 'is_sent', 'created_at')
    list_filter = ('is_sent', 'workshop', 'subject')
