from django.contrib import admin
from . models import *


@admin.register(CostCenter)
class CostCenterAdmin(admin.ModelAdmin):
    list_display = ('title', )
    list_filter = ('created_at', 'updated_at')
    search_fields = ('title', )


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance', 'is_active', 'get_created_at')
    list_filter = ('is_active', 'user', 'created_at', 'updated_at')
    search_fields = ('user', )
    autocomplete_fields = ('user', )


@admin.register(PreInvoice)
class PreInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_title', 'org', 'invoice_number', 'proforma_invoice_number', 'invoice_date', 'fiscal_year', 'get_created_at')
    list_filter = (
        'org',
        'official_type',
        'payment_status',
        'physical_copy_status',
        'project',
        'created_by',
        'fiscal_year',
        'invoice_date',
        'created_at',
    )
    search_fields = ('invoice_number', 'proforma_invoice_number')
    autocomplete_fields = ('project', 'created_by', 'org')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('title', 'wallet', 'amount', 'type', 'status', 'cost_center', 'get_date')
    list_filter = ('wallet', 'type', 'status', 'cost_center', 'project', 'date', 'created_at', 'updated_at')
    search_fields = ('title', )
    autocomplete_fields = ('wallet', 'project', 'cost_center')


@admin.register(FinancialTag)
class FinancialTagAdmin(admin.ModelAdmin):
    list_display = ('title', 'org', 'bg_color', 'text_color', 'get_created_at')
    list_filter = ('org', 'created_at', 'updated_at')
    search_fields = ('title', )
    autocomplete_fields = ('org', )


@admin.register(FinancialAccount)
class FinancialAccountAdmin(admin.ModelAdmin):
    list_display = ('title', 'account_type', 'account_number', 'holder_user', 'org', 'is_active', 'get_created_at')
    list_filter = ('account_type', 'is_active', 'org', 'holder_user', 'created_at', 'updated_at')
    search_fields = ('title', 'account_number')
    autocomplete_fields = ('holder_user', 'org')


@admin.register(FinancialEntry)
class FinancialEntryAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'entry_type', 'account', 'amount', 'date', 'pm_status', 'admin_status', 'get_created_at')
    list_filter = (
        'entry_type',
        'official_type',
        'pm_status',
        'admin_status',
        'project',
        'account',
        'labels',
        'created_by',
        'project_manager',
        'awaiting_approval_user',
        'date',
        'created_at',
        'updated_at',
    )
    search_fields = ('title', 'description')
    autocomplete_fields = ('project', 'created_by', 'project_manager', 'awaiting_approval_user', 'labels', 'account')
    readonly_fields = ('pm_status_updated_at', 'admin_status_updated_at', 'created_at', 'updated_at')


@admin.register(ProjectFinancialStatus)
class ProjectFinancialStatusAdmin(admin.ModelAdmin):
    list_display = ('project', 'net', 'is_negative', 'total_income', 'total_expense', 'total_salary_cost', 'get_calculated_at_shamsi')
    list_filter = ('project', 'is_negative', 'calculated_at', 'created_at', 'updated_at', 'project__created_by__org')
    search_fields = ('project__title',)
    autocomplete_fields = ('project',)
    readonly_fields = ('calculated_at', 'created_at', 'updated_at')
    ordering = ('-calculated_at',)


@admin.register(UserSalaryHistory)
class UserSalaryHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'salary', 'monthly_insurance', 'get_date_from_shamsi', 'get_date_to_shamsi', 'get_created_at')
    list_filter = ('user', 'date_from', 'date_to', 'created_at', 'updated_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'description')
    autocomplete_fields = ('user',)
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-date_from', '-created_at')
