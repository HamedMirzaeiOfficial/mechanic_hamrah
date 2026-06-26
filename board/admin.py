from django.contrib import admin
from .models import Board, BoardTask


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'created_by', 'created_at', 'is_active')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'project__title')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(BoardTask)
class BoardTaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'board', 'status', 'assigned_to', 'priority', 'created_by', 'get_created_at')
    list_filter = ('priority', 'status', 'board', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at', 'get_created_at', 'get_updated_at')

