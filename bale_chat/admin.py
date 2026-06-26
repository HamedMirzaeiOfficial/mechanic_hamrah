from django.contrib import admin
from .models import *


@admin.register(UserBale)
class UserBaleAdmin(admin.ModelAdmin):
    list_display = ('bale_id', 'is_premium', 'disconnect_count')
    search_fields = ('bale_id',)


@admin.register(WaitingUser)
class WaitingUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at')


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ('user1', 'user2', 'is_active', 'created_at')
    list_filter = ('is_active',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'text', 'created_at')
    search_fields = ('text',)
    list_filter = ('created_at',)


@admin.register(BaleUserBinding)
class BaleUserBindingAdmin(admin.ModelAdmin):
    list_display = ('bale_user', 'user', 'created_at')


@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    list_display = ('method', 'url', 'status_code', 'success')
