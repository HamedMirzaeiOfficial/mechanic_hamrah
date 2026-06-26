from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.CreateChatRoomView.as_view(), name='home'),
    path('ajax/rooms-unseen/', views.chat_rooms_unseen_ajax, name='rooms_unseen_ajax'),
    path('ajax/rooms-list/', views.chat_rooms_list_ajax, name='rooms_list_ajax'),
    path('ajax/rooms-exist/', views.chat_rooms_exist_ajax, name='rooms_exist_ajax'),
    path('ajax/room/<slug:slug>/messages/', views.room_messages_ajax, name='room_messages_ajax'),
    path('ajax/room/<slug:slug>/mark-seen/', views.room_mark_seen_ajax, name='room_mark_seen_ajax'),
    path('<str:slug>/', views.RoomView.as_view(), name='private_room'),
    path('<str:slug>/', views.RoomView.as_view(), name='group_room'),
    # path('delete/<int:id>/', views.delete_chat, name='delete_chat'),
    path('delete_message/<int:message_id>/', views.delete_message, name='delete_message'),
    path('edit_message/<int:message_id>/', views.edit_message, name='edit_message'),
    path('delete/<int:id>/', views.delete_chat, name='delete_chat'),

]
