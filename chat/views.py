from django.shortcuts import render, redirect, get_object_or_404
from .models import ChatRoom, Message, MessageSeenLog
from django.views.generic import View
from .forms import CreateChatRoomForm, CreatePrivateChatForm, AddUserToGroupForm, RemoveUserFromGroupForm
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.models import User
from .mixins import AccessMixin
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.views import generic
import os
from django.db.models import Q
from django.conf import settings
from django.middleware.csrf import get_token
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.template.loader import render_to_string
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone

"""" this function return a dict that containts information about messages of every chat rooms """
def get_chat_rooms_with_last_message(type, user):
    chat_rooms = ChatRoom.objects.filter(type=type, users__in=[user])
    chat_rooms_with_last_message = []
    new_user = None
    

    for room in chat_rooms:
        if type == 'PRIVATE':
            slug = room.slug.replace('-', '')
            slug = slug.replace(user.username, '')
            new_user = User.objects.get(username=slug)

        messages = Message.objects.filter(chat_room=room).order_by('-created_at')
        last_message = messages.first()
        seen_messages_by_user = messages.filter(seen_by=user)

        created_at_value = None
        if last_message:
            created_at_raw = getattr(last_message, 'get_created_at', None)
            if callable(created_at_raw):
                created_at_value = created_at_raw()
            else:
                created_at_value = created_at_raw

        chat_rooms_with_last_message.append({
            'id': room.id,
            'room_name': room.name,
            'room_slug': room.slug,
            'creator': room.creator,
            'room_type': type,  
            'users': room.users.all(), 
            'user': new_user, 
            'last_message': {
                'message': (
                    'این پیام حذف شده است'
                    if last_message and last_message.is_deleted
                    else (last_message.message if last_message else None)
                ),
                'created_at': created_at_value,
                'sender': last_message.sender.username if last_message and last_message.sender else None,
                'file_data_type': (
                    None
                    if last_message and last_message.is_deleted
                    else (last_message.file_data_type if last_message else None)
                ),
                'is_deleted': bool(last_message.is_deleted) if last_message else False,
            }, 
            'num_unseen_messages': messages.count() - seen_messages_by_user.count(), 
            '_sort_created_at': last_message.created_at if last_message else room.created_at,
        })

    chat_rooms_with_last_message.sort(
        key=lambda item: item.get('_sort_created_at'),
        reverse=True,
    )
    for item in chat_rooms_with_last_message:
        item.pop('_sort_created_at', None)

    return chat_rooms_with_last_message


def _serialize_reply_preview(reply_message):
    if not reply_message:
        return None
    if reply_message.is_deleted:
        text = 'این پیام حذف شده است'
    else:
        text = reply_message.message or ''
        if not text and reply_message.file:
            text = '🖼️ عکس' if reply_message.file_data_type == 'image' else '📎 فایل'
    return {
        'id': reply_message.id,
        'sender_username': reply_message.sender.username if reply_message.sender else '',
        'text': text[:120],
    }


def _serialize_message_payload(message_obj):
    created_at_raw = getattr(message_obj, 'get_created_at', None)
    created_at = created_at_raw() if callable(created_at_raw) else created_at_raw
    created_at_date_raw = getattr(message_obj, 'get_created_at__date', None)
    created_at_date = created_at_date_raw() if callable(created_at_date_raw) else created_at_date_raw
    edited_at_raw = getattr(message_obj, 'get_edited_at', None)
    edited_at = edited_at_raw() if callable(edited_at_raw) else edited_at_raw
    seen_by_others_ids = list(message_obj.seen_by.exclude(id=message_obj.sender_id).values_list('id', flat=True))
    return {
        'id': message_obj.id,
        'username': message_obj.sender.username if message_obj.sender else '',
        'sender_id': message_obj.sender_id,
        'avatar_url': (message_obj.sender.avatar.url if getattr(message_obj.sender, 'avatar', None) else ''),
        'message': ('این پیام حذف شده است' if message_obj.is_deleted else (message_obj.message or '')),
        'file_name': '' if message_obj.is_deleted else (message_obj.file.name if message_obj.file else ''),
        'file_url': '' if message_obj.is_deleted else (message_obj.file.url if message_obj.file else ''),
        'file_data_type': '' if message_obj.is_deleted else (message_obj.file_data_type or ''),
        'is_deleted': bool(message_obj.is_deleted),
        'is_edited': bool(message_obj.is_edited),
        'edited_at': edited_at or '',
        'created_at': created_at,
        'created_at_date': created_at_date,
        'reply_to': _serialize_reply_preview(message_obj.reply_to),
        'seen_by_others_ids': seen_by_others_ids,
    }


def _broadcast_seen_update(room_slug, message_obj):
    channel_layer = get_channel_layer()
    if not channel_layer:
        return
    seen_by_others_ids = list(message_obj.seen_by.exclude(id=message_obj.sender_id).values_list('id', flat=True))
    async_to_sync(channel_layer.group_send)(
        f'chat_{room_slug}',
        {
            'type': 'update_seen',
            'message_id': message_obj.id,
            'seen_by_others_ids': seen_by_others_ids,
        }
    )


def _broadcast_chat_list_update(chat_room, message_obj):
    channel_layer = get_channel_layer()
    if not channel_layer:
        return
    user_ids = list(chat_room.users.values_list('id', flat=True))
    for user_id in user_ids:
        async_to_sync(channel_layer.group_send)(
            f'chat_list_user_{user_id}',
            {
                'type': 'chat_list_update',
                'room_slug': chat_room.slug,
                'room_type': chat_room.type,
                'message_id': message_obj.id,
                'sender_id': message_obj.sender_id,
            }
        )


def _broadcast_message_deleted(chat_room, message_obj):
    channel_layer = get_channel_layer()
    if not channel_layer:
        return
    async_to_sync(channel_layer.group_send)(
        f'chat_{chat_room.slug}',
        {
            'type': 'message_deleted',
            'message_id': message_obj.id,
        }
    )


def _broadcast_message_edited(chat_room, message_obj):
    channel_layer = get_channel_layer()
    if not channel_layer:
        return
    edited_at_raw = getattr(message_obj, 'get_edited_at', None)
    edited_at = edited_at_raw() if callable(edited_at_raw) else edited_at_raw
    async_to_sync(channel_layer.group_send)(
        f'chat_{chat_room.slug}',
        {
            'type': 'message_edited',
            'message_id': message_obj.id,
            'message': message_obj.message or '',
            'edited_at': edited_at or '',
        }
    )


""" this view show chat room(PRIVATE or GROUP) """
class RoomView(AccessMixin, View):
    model_form = AddUserToGroupForm
    remove_form_class = RemoveUserFromGroupForm

    def get(self, request, *args, **kwargs):
        initial_page_size = 40
        pane_mode = request.GET.get('pane') == '1'
        chat_room = get_object_or_404(ChatRoom, slug=kwargs['slug'])
        csrf_token_value = get_token(request)
        add_user_form = self.model_form(current_user=request.user.username)
        remove_user_form = self.remove_form_class(room_slug=chat_room.slug)
        latest_qs = Message.objects.filter(chat_room=chat_room).select_related('sender', 'reply_to', 'reply_to__sender').order_by('-id')
        chat_messages = list(reversed(list(latest_qs[:initial_page_size])))
        chat_message_ids = [m.id for m in chat_messages]
        has_older_messages = False
        if chat_messages:
            has_older_messages = Message.objects.filter(
                chat_room=chat_room,
                id__lt=chat_messages[0].id,
            ).exists()

        unseen_loaded_messages = Message.objects.filter(id__in=chat_message_ids).exclude(seen_by=request.user)
        for message in unseen_loaded_messages:
            message.seen_by.add(request.user)
            message.save()
            MessageSeenLog.objects.get_or_create(message=message, user=request.user)
            _broadcast_seen_update(chat_room.slug, message)

        slug = chat_room.slug.replace('-', '')
        slug = slug.replace(request.user.username, '')
        try:
            connect_user = User.objects.get(username=slug)
        except:
            connect_user = None

        user_list = User.objects.exclude(pk__in=chat_room.users.all())
        room_display_name = chat_room.name
        pane_presence_text = ''
        if chat_room.type == 'PRIVATE' and connect_user:
            room_display_name = connect_user.get_full_name() or connect_user.username
            try:
                pane_presence_text = 'آنلاین' if getattr(connect_user.status, 'online', False) else 'آفلاین'
            except Exception:
                pane_presence_text = ''

        context = {
            'room_type': chat_room.type,
            'room_name': room_display_name,
            'room_slug': chat_room.slug,
            'room': chat_room,   
            'chat_messages': chat_messages,
            'current_user': request.user.username,
            'connect_user': connect_user,
            'pane_presence_text': pane_presence_text,
            'add_user_form': add_user_form,
            'remove_user_form': remove_user_form,
            'user_list': user_list,
            'connection': 'wss' if os.getenv('PRODUCTION') == 'True' else 'ws',
            'chat_force_http_fallback': getattr(settings, 'CHAT_FORCE_HTTP_FALLBACK', False),
            'csrf_token_value': csrf_token_value,
            'chat_has_older_messages': has_older_messages,
        }
        context['seen_by_others_ids_map'] = {
            m.id: list(m.seen_by.exclude(id=m.sender_id).values_list('id', flat=True))
            for m in chat_messages
        }

        if pane_mode:
            return render(request, 'chat/pane/chat_room_pane.html', context)

        if chat_room.type == 'PRIVATE':
            return render(request, 'chat/private_chat_room.html', context)
        return render(request, 'chat/group_chat_room.html', context)


    def post(self, request, *args, **kwargs):
        chat_room = get_object_or_404(ChatRoom, slug=kwargs['slug'])
        initial_page_size = 40
        csrf_token_value = get_token(request)
        add_user_form = AddUserToGroupForm(request.POST)
        remove_user_form = RemoveUserFromGroupForm(room_slug=chat_room.slug, data=request.POST)
        latest_qs = Message.objects.filter(chat_room=chat_room).select_related('sender', 'reply_to', 'reply_to__sender').order_by('-id')
        chat_messages = list(reversed(list(latest_qs[:initial_page_size])))
        has_older_messages = False
        if chat_messages:
            has_older_messages = Message.objects.filter(
                chat_room=chat_room,
                id__lt=chat_messages[0].id,
            ).exists()
        user_list = User.objects.exclude(pk__in=chat_room.users.all())

        slug = chat_room.slug.replace('-', '')
        slug = slug.replace(request.user.username, '')
        try:
            connect_user = User.objects.get(username=slug)
        except:
            connect_user = None

        room_display_name = chat_room.name
        pane_presence_text = ''
        if chat_room.type == 'PRIVATE' and connect_user:
            room_display_name = connect_user.get_full_name() or connect_user.username
            try:
                pane_presence_text = 'آنلاین' if getattr(connect_user.status, 'online', False) else 'آفلاین'
            except Exception:
                pane_presence_text = ''

        context = {
            'add_user_form': add_user_form,
            'remove_user_form': remove_user_form,
            'room_type': chat_room.type,
            'room_name': room_display_name,
            'room_slug': chat_room.slug,
            'room': chat_room,
            'chat_messages': chat_messages,
            'current_user': self.request.user.username,
            'user_list': user_list,
            'connect_user': connect_user,
            'pane_presence_text': pane_presence_text,
            'connection': 'wss' if os.getenv('PRODUCTION') == 'True' else 'ws',
            'chat_force_http_fallback': getattr(settings, 'CHAT_FORCE_HTTP_FALLBACK', False),
            'csrf_token_value': csrf_token_value,
            'chat_has_older_messages': has_older_messages,
        }
        context['seen_by_others_ids_map'] = {
            m.id: list(m.seen_by.exclude(id=m.sender_id).values_list('id', flat=True))
            for m in chat_messages
        }


        if 'selected_usernames' in request.POST:
            if add_user_form.is_valid():
                users = add_user_form.cleaned_data['selected_usernames']
                chat_room.users.add(*users)
                chat_room.save()
                return render(request, 'chat/group_chat_room.html', context)

        elif 'selected_users' in request.POST:
            if remove_user_form.is_valid():
                users = remove_user_form.cleaned_data['selected_users']
                chat_room.users.remove(*users)
                chat_room.save()
                return render(request, 'chat/group_chat_room.html', context)
        

        return render(request, 'chat/group_chat_room.html', context)



""" this view show index page and hendle creating groups and private chats with two form:
    1- form_1: for Group chats
    2- form_2: for Private chats
"""
class CreateChatRoomView(LoginRequiredMixin, View):
    template_name = 'chat/chat_list.html'
    

    def get(self, request, *args, **kwargs):
        current_user = request.user
        # get all messages and inforamtion of private and publich chat rooms
        chat_rooms = get_chat_rooms_with_last_message(type='GROUP', user=request.user)
        private_chat_rooms = get_chat_rooms_with_last_message(type='PRIVATE', user=request.user)
        form_1 = CreateChatRoomForm(current_user=request.user.username)
        form_2 = CreatePrivateChatForm()
        # get all users except current user for showing list of users that can send message to them.
        users = User.objects.filter(org=request.user.org).exclude(username=request.user.username)
        # Only exclude users that already have a PRIVATE room with current user.
        existing_private_user_ids = set()
        private_rooms = ChatRoom.objects.filter(type='PRIVATE', users=current_user).prefetch_related('users')
        for room in private_rooms:
            for member in room.users.all():
                if member.id != current_user.id:
                    existing_private_user_ids.add(member.id)

        new_users_pv_list = users.exclude(id__in=existing_private_user_ids)
        # new_users_pv_list = User.objects.exclude(username=request.user.username)
        
        context = {}
        context["form_1"] = form_1
        context["form_2"] = form_2
        context["chat_rooms"] = chat_rooms
        context["new_users_pv_list"] = new_users_pv_list
        context["private_chat_rooms"] = private_chat_rooms
        context["users"] = private_chat_rooms
        context['all_users'] = users
        context['chat_force_http_fallback'] = getattr(settings, 'CHAT_FORCE_HTTP_FALLBACK', False)

        return render(request, self.template_name, context)

    
    def post(self, request, *args, **kwargs):
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        group_request = 'selected_usernames' in request.POST
        private_request = 'selceted_username' in request.POST

        # Always instantiate both forms for template fallback.
        form_1 = CreateChatRoomForm(request.POST or None, current_user=request.user.username)
        form_2 = CreatePrivateChatForm(request.POST or None)

        room_name = None

        if group_request:
            if form_1.is_valid():
                room_name = form_1.cleaned_data['name']
                users = form_1.cleaned_data['selected_usernames']

                chat_room, _ = ChatRoom.objects.get_or_create(name=room_name)
                chat_room.type = 'GROUP'
                chat_room.creator = request.user
                chat_room.users.add(*users)
                chat_room.users.add(request.user)
                chat_room.save()

                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': 'گفتگوی گروهی ساخته شد',
                        'room_type': 'GROUP',
                        'room_slug': chat_room.slug,
                    })
                return redirect(reverse('chat:group_room', args=[chat_room.slug]))

            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': 'خطا در ایجاد گروه',
                    'errors': {'form_1': form_1.errors},
                }, status=400)

        if private_request:
            if form_2.is_valid():
                if request.user.username > form_2.cleaned_data['selceted_username']:
                    room_name = f"{request.user.username}-{form_2.cleaned_data['selceted_username']}"
                else:
                    room_name = f"{form_2.cleaned_data['selceted_username']}-{request.user.username}"

                chat_room, _ = ChatRoom.objects.get_or_create(name=room_name, slug=room_name)
                chat_room.type = 'PRIVATE'
                chat_room.creator = request.user
                user = User.objects.get(username=form_2.cleaned_data['selceted_username'])
                chat_room.users.add(request.user)
                chat_room.users.add(user)
                chat_room.save()

                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': 'گفتگوی خصوصی ساخته شد',
                        'room_type': 'PRIVATE',
                        'room_slug': chat_room.slug,
                    })
                return redirect(reverse('chat:private_room', args=[chat_room.slug]))

            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': 'خطا در ایجاد گفتگو خصوصی',
                    'errors': {'form_2': form_2.errors},
                }, status=400)

        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'خطا در ثبت درخواست',
                'errors': {
                    'form_1': form_1.errors,
                    'form_2': form_2.errors,
                },
            }, status=400)

        return render(request, self.template_name, {'form_1': form_1, 'form_2': form_2})


class ChatRoomDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = ChatRoom
    success_url = reverse_lazy('chat:home')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        chat_room = self.object
        user = request.user
        return super().post(request, *args, **kwargs)


def delete_chat(request, id):
    chat = get_object_or_404(ChatRoom, id=id)
    if chat and chat.creator == request.user:
        chat.delete()
    response_data = {'success_url': reverse('chat:home')}
    return JsonResponse(response_data)




@csrf_exempt
@login_required
def delete_message(request, message_id):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)

    message = get_object_or_404(Message, id=message_id)
    chat_room = message.chat_room  # Get the associated chat room
    if request.user != message.sender:
        return JsonResponse({'success': False, 'message': 'Forbidden'}, status=403)

    if not message.is_deleted:
        message.is_deleted = True
        message.deleted_at = timezone.now()
        message.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])

    _broadcast_message_deleted(chat_room, message)
    _broadcast_chat_list_update(chat_room, message)
    return JsonResponse({'success': True, 'message_id': message.id})


@csrf_exempt
@login_required
def edit_message(request, message_id):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)

    message_obj = get_object_or_404(Message, id=message_id)
    if request.user != message_obj.sender:
        return JsonResponse({'success': False, 'message': 'Forbidden'}, status=403)

    if message_obj.is_deleted:
        return JsonResponse({'success': False, 'message': 'Deleted message cannot be edited'}, status=400)

    if message_obj.file:
        return JsonResponse({'success': False, 'message': 'File message cannot be edited'}, status=400)

    new_text = (request.POST.get('message') or '').strip()
    if not new_text:
        return JsonResponse({'success': False, 'message': 'متن پیام نمی‌تواند خالی باشد.'}, status=400)

    message_obj.message = new_text
    message_obj.is_edited = True
    message_obj.edited_at = timezone.now()
    message_obj.save(update_fields=['message', 'is_edited', 'edited_at', 'updated_at'])

    _broadcast_message_edited(message_obj.chat_room, message_obj)
    _broadcast_chat_list_update(message_obj.chat_room, message_obj)
    return JsonResponse({
        'success': True,
        'message_id': message_obj.id,
        'message': new_text,
        'edited_at': message_obj.get_edited_at(),
    })


@login_required
def chat_rooms_unseen_ajax(request):
    """
    Real-time-ish polling endpoint for chat_list unseen counters.
    Returns unseen counts for private and group rooms for the current user.
    """
    private_chat_rooms = get_chat_rooms_with_last_message(type='PRIVATE', user=request.user)
    group_chat_rooms = get_chat_rooms_with_last_message(type='GROUP', user=request.user)

    return JsonResponse({
        'private': [
            {
                'room_slug': r['room_slug'],
                'num_unseen_messages': r['num_unseen_messages'],
                'last_message': {
                    'message': (r['last_message']['message'] if r['last_message'] else None),
                    'created_at': (r['last_message']['created_at'] if r['last_message'] else None),
                    'file_data_type': (r['last_message']['file_data_type'] if r['last_message'] else None),
                    'is_deleted': (r['last_message']['is_deleted'] if r['last_message'] else False),
                },
            }
            for r in private_chat_rooms
        ],
        'group': [
            {
                'room_slug': r['room_slug'],
                'num_unseen_messages': r['num_unseen_messages'],
                'last_message': {
                    'message': (r['last_message']['message'] if r['last_message'] else None),
                    'created_at': (r['last_message']['created_at'] if r['last_message'] else None),
                    'file_data_type': (r['last_message']['file_data_type'] if r['last_message'] else None),
                    'is_deleted': (r['last_message']['is_deleted'] if r['last_message'] else False),
                },
            }
            for r in group_chat_rooms
        ],
    })


@login_required
def chat_rooms_list_ajax(request):
    """
    Real-time polling endpoint:
    returns HTML for both chat list <tbody> blocks.
    """
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'success': False, 'message': 'Bad request'}, status=400)

    private_chat_rooms = get_chat_rooms_with_last_message(type='PRIVATE', user=request.user)
    chat_rooms = get_chat_rooms_with_last_message(type='GROUP', user=request.user)

    private_html = render_to_string(
        'chat/partials/private_chat_rooms_tbody.html',
        {'private_chat_rooms': private_chat_rooms},
        request=request,
    )
    group_html = render_to_string(
        'chat/partials/group_chat_rooms_tbody.html',
        {'chat_rooms': chat_rooms},
        request=request,
    )

    return JsonResponse({
        'success': True,
        'private_html': private_html,
        'group_html': group_html,
    })


@login_required
def chat_rooms_exist_ajax(request):
    """
    Lightweight polling endpoint:
    Returns slugs of existing rooms for the current user.
    Used only to detect deleted rooms without re-rendering the full list each time.
    """
    private_chat_rooms = get_chat_rooms_with_last_message(type='PRIVATE', user=request.user)
    group_chat_rooms = get_chat_rooms_with_last_message(type='GROUP', user=request.user)

    return JsonResponse({
        'success': True,
        'private_slugs': [r['room_slug'] for r in private_chat_rooms],
        'group_slugs': [r['room_slug'] for r in group_chat_rooms],
    })


@csrf_exempt
@login_required
def room_messages_ajax(request, slug):
    room = get_object_or_404(ChatRoom, slug=slug)
    # Allow GET (message history polling) to work even if the room membership is out-of-sync.
    # Keep POST protected, but auto-heal a few valid legacy cases to avoid false 403s in production.
    if request.method == 'POST' and not room.users.filter(id=request.user.id).exists():
        can_auto_join = False
        if room.type == 'PRIVATE' and request.user.username in (room.slug or '').split('-'):
            can_auto_join = True
        elif room.creator_id == request.user.id:
            can_auto_join = True

        if can_auto_join:
            room.users.add(request.user)
            room.save()
        else:
            return JsonResponse({'success': False, 'message': 'Forbidden'}, status=403)

    if request.method == 'POST':
        message = (request.POST.get('message') or '').strip()
        uploaded_file = request.FILES.get('file')
        reply_to_id = request.POST.get('reply_to_id')
        reply_to = None
        if reply_to_id:
            try:
                reply_to = Message.objects.filter(chat_room=room, id=int(reply_to_id)).first()
            except (TypeError, ValueError):
                reply_to = None
        if not message and not uploaded_file:
            return JsonResponse({'success': False, 'message': 'متن پیام خالی است'}, status=400)

        file_data_type = None
        if uploaded_file:
            ext = uploaded_file.name.split('.')[-1].lower() if '.' in uploaded_file.name else ''
            if ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tif', 'tiff', 'svg', 'webp']:
                file_data_type = 'image'
            elif ext in ['mp3', 'wav', 'flac', 'aac', 'ogg', 'aiff', 'aif', 'webm', 'opus', 'm4a']:
                file_data_type = 'music'
            elif ext in ['mp4', 'avi', 'mkv', 'mov', 'wmv']:
                file_data_type = 'movie'
            elif ext in ['doc', 'docx', 'pdf', 'txt', 'rtf', 'odt']:
                file_data_type = 'document'
            elif ext in ['rar', 'zip', 'gz', 'tar']:
                file_data_type = 'zip'
            else:
                file_data_type = ext or 'unknown'

        message_obj = Message.objects.create(
            chat_room=room,
            sender=request.user,
            message=message or None,
            file=uploaded_file if uploaded_file else None,
            file_data_type=file_data_type,
            reply_to=reply_to,
            is_pinned=False,
        )
        message_obj.seen_by.add(request.user)
        MessageSeenLog.objects.get_or_create(message=message_obj, user=request.user)
        _broadcast_chat_list_update(room, message_obj)

        payload = _serialize_message_payload(message_obj)
        return JsonResponse({
            'success': True,
            'message': payload,
        })

    after_id_raw = request.GET.get('after_id', '0')
    before_id_raw = request.GET.get('before_id', '')
    limit_raw = request.GET.get('limit', '40')
    try:
        after_id = int(after_id_raw)
    except (TypeError, ValueError):
        after_id = 0
    try:
        before_id = int(before_id_raw) if before_id_raw else 0
    except (TypeError, ValueError):
        before_id = 0
    try:
        page_limit = int(limit_raw)
    except (TypeError, ValueError):
        page_limit = 40
    page_limit = max(1, min(page_limit, 80))

    if before_id > 0:
        qs = Message.objects.filter(chat_room=room).select_related('sender').filter(id__lt=before_id).order_by('-id')
        messages = list(reversed(list(qs[:page_limit])))
        has_more = False
        if messages:
            has_more = Message.objects.filter(chat_room=room, id__lt=messages[0].id).exists()
    else:
        qs = Message.objects.filter(chat_room=room).select_related('sender').order_by('id')
        if after_id > 0:
            qs = qs.filter(id__gt=after_id)
        messages = list(qs[:120])
        has_more = False

    if messages:
        for msg in messages:
            if not msg.seen_by.filter(id=request.user.id).exists():
                msg.seen_by.add(request.user)
                MessageSeenLog.objects.get_or_create(message=msg, user=request.user)
                _broadcast_seen_update(room.slug, msg)

    payload = []
    for msg in messages:
        payload.append(_serialize_message_payload(msg))

    return JsonResponse({'success': True, 'messages': payload, 'has_more': has_more})


@csrf_exempt
@login_required
def room_mark_seen_ajax(request, slug):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)

    room = get_object_or_404(ChatRoom, slug=slug)
    if not room.users.filter(id=request.user.id).exists():
        can_auto_join = False
        if room.type == 'PRIVATE' and request.user.username in (room.slug or '').split('-'):
            can_auto_join = True
        elif room.creator_id == request.user.id:
            can_auto_join = True

        if can_auto_join:
            room.users.add(request.user)
            room.save()
        else:
            return JsonResponse({'success': False, 'message': 'Forbidden'}, status=403)

    raw_ids = (request.POST.get('message_ids') or '').strip()
    if not raw_ids:
        return JsonResponse({'success': True, 'updated_ids': []})

    updated_ids = []
    candidate_ids = []
    for part in raw_ids.split(','):
        part = part.strip()
        if not part:
            continue
        try:
            candidate_ids.append(int(part))
        except (TypeError, ValueError):
            continue

    if not candidate_ids:
        return JsonResponse({'success': True, 'updated_ids': []})

    messages = Message.objects.filter(
        chat_room=room,
        id__in=candidate_ids,
    ).exclude(sender=request.user).select_related('sender')

    for msg in messages:
        if msg.seen_by.filter(id=request.user.id).exists():
            continue
        msg.seen_by.add(request.user)
        MessageSeenLog.objects.get_or_create(message=msg, user=request.user)
        _broadcast_seen_update(room.slug, msg)
        updated_ids.append(msg.id)

    return JsonResponse({'success': True, 'updated_ids': updated_ids})


