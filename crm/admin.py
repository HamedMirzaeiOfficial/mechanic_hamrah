from django.contrib import admin
from .models import *


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'line', 'get_created_at')
    list_filter = ('line', 'created_at')
    search_fields = ('title', )
    autocomplete_fields = ('line', )


@admin.register(Line)
class LineAdmin(admin.ModelAdmin):
    list_display = ('title',  'get_created_at')
    list_filter = ( 'created_at', )
    search_fields = ('title', )


@admin.register(IntroductionType)
class IntroductionTypeAdmin(admin.ModelAdmin):
    list_display = ('title',  'get_created_at')
    list_filter = ( 'created_at', )
    search_fields = ('title', )


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'created_by', 'assigned_to', 'introduction', 'get_created_at')
    list_filter = ( 'created_at', 'created_by', 'assigned_to', 'introduction')
    search_fields = ('customer_name', )
    autocomplete_fields = ('created_by', 'assigned_to', 'lines', 'products')


@admin.register(Activity)
class LeadProcessAdmin(admin.ModelAdmin):
    list_display = ('lead', 'created_by', 'assigned_to', 'description', 'get_date', 'get_created_at')
    list_filter = ( 'lead', 'created_by', 'assigned_to', 'date', 'created_at')
    search_fields = ('customer_name', )
    autocomplete_fields = ('lead', 'created_by', 'assigned_to')


@admin.register(AttachmentFile)
class AttachmentFileAdmin(admin.ModelAdmin):
    pass
