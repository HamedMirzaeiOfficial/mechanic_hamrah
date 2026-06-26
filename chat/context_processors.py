from accounts.models import User
from django.db.models import Q, Count, F, Sum
from chat.models import Message, ChatRoom, MessageReminder


def unread_messages(request):
    context = {}
    user = request.user
    if user.is_authenticated:
        all_unread_messages = 0
        # Avoid prefetching Message objects here: if DB schema is ahead/behind,
        # prefetch will try to select all Message columns (including optional ones).
        chat_rooms = ChatRoom.objects.filter(users__in=[user])
        for chat_room in chat_rooms:
            messages = chat_room.messages.all()
            read_messages_by_user = messages.filter(Q(seen_by=user))
            unread_messages_in_group = messages.count() - read_messages_by_user.count()
            all_unread_messages += unread_messages_in_group
        context["unread_messages"] = all_unread_messages
    return context
    
