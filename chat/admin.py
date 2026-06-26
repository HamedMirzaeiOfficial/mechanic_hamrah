from django.contrib import admin
from .models import ChatRoom, Message, UserStatus, Notification

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', )
    list_filter = ('sender', 'recipient', 'timestamp')
    autocomplete_fields = ('sender', 'recipient')

@admin.register(UserStatus)
class UserStatusAdmin(admin.ModelAdmin):
    list_display = ('user', 'online')
    list_filter = ('user', 'online')
    autocomplete_fields = ('user', )


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'type', 'creator', 'get_created_at')
    list_filter = ('type', 'created_at')
    search_fields = ('name', 'slug')
    autocomplete_fields = ('creator', 'users')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('chat_room', 'sender', 'get_short_message', 'get_created_at')
    list_filter = ('chat_room', 'created_at')
    autocomplete_fields = ('chat_room', 'sender', 'seen_by')
