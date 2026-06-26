import json
import base64
from io import BytesIO
from django.core.files.base import ContentFile
from django.utils.text import get_valid_filename
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from accounts.models import User
from .models import Message, ChatRoom, UserStatus, Notification, MessageSeenLog
from django.core.files import File
from django.conf import settings


class ChatRoomConsumer(AsyncWebsocketConsumer):
    @staticmethod
    def _serialize_reply_preview(message_obj):
        if not message_obj.reply_to:
            return None
        if message_obj.reply_to.is_deleted:
            text = 'این پیام حذف شده است'
        else:
            text = message_obj.reply_to.message or ''
            if not text and message_obj.reply_to.file:
                text = '🖼️ عکس' if message_obj.reply_to.file_data_type == 'image' else '📎 فایل'
        return {
            'id': message_obj.reply_to.id,
            'sender_username': message_obj.reply_to.sender.username if message_obj.reply_to.sender else '',
            'text': text[:120],
        }

    @staticmethod
    def _created_at_value(message_obj):
        created_at_raw = getattr(message_obj, 'get_created_at', None)
        return created_at_raw() if callable(created_at_raw) else created_at_raw

    @staticmethod
    def _created_at_date_label(message_obj):
        created_at_date_raw = getattr(message_obj, 'get_created_at__date', None)
        return created_at_date_raw() if callable(created_at_date_raw) else created_at_date_raw

    @sync_to_async
    def _mark_unseen_messages(self):
        unseen = Message.objects.filter(chat_room=self.chat_room).exclude(seen_by=self.sender)
        updated_ids = []
        for msg in unseen:
            msg.seen_by.add(self.sender)
            MessageSeenLog.objects.get_or_create(message=msg, user=self.sender)
            updated_ids.append(msg.id)
        return updated_ids

    @sync_to_async
    def _seen_ids_for_message(self, message_id):
        msg = Message.objects.filter(id=message_id).select_related('sender').first()
        if not msg:
            return []
        return list(msg.seen_by.exclude(id=msg.sender_id).values_list('id', flat=True))

    @sync_to_async
    def _mark_message_seen_for_current_user(self, message_id):
        msg = Message.objects.filter(id=message_id).select_related('sender').first()
        if not msg:
            return None
        if msg.seen_by.filter(id=self.sender.id).exists():
            return None
        msg.seen_by.add(self.sender)
        MessageSeenLog.objects.get_or_create(message=msg, user=self.sender)
        return {
            'message_id': msg.id,
            'seen_by_others_ids': list(
                msg.seen_by.exclude(id=msg.sender_id).values_list('id', flat=True)
            ),
        }

    async def _broadcast_chat_list_update(self, message_obj):
        user_ids = await sync_to_async(
            lambda: list(self.chat_room.users.values_list('id', flat=True))
        )()
        for user_id in user_ids:
            await self.channel_layer.group_send(
                f'chat_list_user_{user_id}',
                {
                    'type': 'chat_list_update',
                    'room_slug': self.room_slug,
                    'room_type': self.chat_room.type,
                    'message_id': message_obj.id,
                    'sender_id': self.sender.id,
                }
            )

    async def connect(self):
        self.room_slug = self.scope['url_route']['kwargs']['room_slug']
        self.room_group_name = f'chat_{self.room_slug}'
        self.sender = self.scope['user']

        # Update user status to online when connect happens.
        user_status, _ = await sync_to_async(UserStatus.objects.get_or_create)(user=self.scope['user'])
        user_status.online = True
        user_status.user = self.scope['user']
        await sync_to_async(user_status.save)()
        

        # Add the sender to the seen_by field of all messages in the chat room
        self.chat_room = await sync_to_async(ChatRoom.objects.get)(slug=self.room_slug)
        # messages = await sync_to_async(list)(Message.objects.filter(chat_room=self.chat_room))
        # for message in messages:
        #     await sync_to_async(message.seen_by.add)(self.sender)

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        updated_ids = await self._mark_unseen_messages()
        for message_id in updated_ids:
            seen_ids = await self._seen_ids_for_message(message_id)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'update_seen',
                    'message_id': message_id,
                    'seen_by_others_ids': seen_ids,
                }
            )


    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message = text_data_json.get('message')
        file_data = text_data_json.get('file_data')
        reply_to_id = text_data_json.get('reply_to_id')
        
        # Get user status
        online = await sync_to_async(UserStatus.objects.get)(user=self.sender)

        if file_data:
            # Handle file data
            file_name = file_data['name']
            file_content = file_data['content']
            # Convert base64-encoded file content to bytes
            file_content_bytes = base64.b64decode(file_content)

            # Create a BytesIO object from the bytes
            file_content_io = BytesIO(file_content_bytes)

            # Sanitize the file name using get_valid_filename
            sanitized_file_name = get_valid_filename(file_name)

            # Create a File object from the BytesIO object
            file = File(file_content_io, name=sanitized_file_name)

            # Create a Message with the file and other relevant data
            file_name = file.name
            file_data_type = 'unknown'
            ext = file_name.split('.')[-1].lower()
            if ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tif', 'tiff', 'svg']:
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
                file_data_type = ext
            reply_to = None
            if reply_to_id:
                try:
                    reply_to = await sync_to_async(
                        Message.objects.filter(
                            chat_room=self.chat_room,
                            id=int(reply_to_id)
                        ).select_related('sender').first
                    )()
                except (TypeError, ValueError):
                    reply_to = None
            message_obj = await sync_to_async(Message.objects.create)(
                chat_room=self.chat_room,
                sender=self.sender,
                file=file,
                file_data_type=file_data_type,
                is_pinned=False,
                reply_to=reply_to,
            )
            await sync_to_async(message_obj.seen_by.add)(self.sender)
            await sync_to_async(MessageSeenLog.objects.get_or_create)(message=message_obj, user=self.sender)
            
            # Send the file information to other users in the chat room
            seen_by_users = await sync_to_async(message_obj.seen_by.all)()
            seen_by_usernames = await sync_to_async(lambda: [user.username for user in seen_by_users])()

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_room_file',
                    'username': self.sender.username,
                    'avatar_url': (self.sender.avatar.url if getattr(self.sender, 'avatar', None) else ''),
                    'online': online.is_online() if online else False,
                    'file_name': file_name,
                    'file_data_type': file_data_type,
                    'file_url': f"{settings.MEDIA_URL}chat_files/{file.name}",
                    'file_id': message_obj.id, 
                    'seen_by': seen_by_usernames,
                    'created_at': self._created_at_value(message_obj),
                    'created_at_date': self._created_at_date_label(message_obj),
                    'reply_to': self._serialize_reply_preview(message_obj),
                }
            )
            await self.channel_layer.group_send(
                self.room_group_name, 
                {
                    'type': 'update_seen', 
                    'message_id': message_obj.id,
                    'seen_by_others_ids': [],
                }
            )
            await self._broadcast_chat_list_update(message_obj)

        elif message:
            reply_to = None
            if reply_to_id:
                try:
                    reply_to = await sync_to_async(
                        Message.objects.filter(
                            chat_room=self.chat_room,
                            id=int(reply_to_id)
                        ).select_related('sender').first
                    )()
                except (TypeError, ValueError):
                    reply_to = None
            # Create an object of message
            message_obj = await sync_to_async(Message.objects.create)(
                chat_room=self.chat_room,
                sender=self.sender,
                message=message,
                is_pinned=False,
                reply_to=reply_to,
            )
            await sync_to_async(message_obj.seen_by.add)(self.sender)
            await sync_to_async(MessageSeenLog.objects.get_or_create)(message=message_obj, user=self.sender)
            # add user to list of seen by users and create a list of usernames
            seen_by_users = await sync_to_async(message_obj.seen_by.all)()
            seen_by_users = await sync_to_async(seen_by_users.exclude)(username=self.sender.username)
            seen_by_usernames = await sync_to_async(lambda: [user.username for user in seen_by_users])()

           
            # Create notifications for all users in the chat room (excluding the sender)
            recipients = await sync_to_async(list)(self.chat_room.users.exclude(username=self.sender.username))   
            for recipient in recipients:
                notif = await sync_to_async(Notification.objects.create)(sender=self.sender, recipient=recipient, message=message)
            

            # Send the regular message to other users in the chat room
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_room_message',
                    'message': message,
                    'username': self.sender.username,
                    'avatar_url': (self.sender.avatar.url if getattr(self.sender, 'avatar', None) else ''),
                    'online': online.is_online() if online else False,
                    'seen_by': seen_by_usernames,
                    'message_id': message_obj.id, 
                    'created_at': self._created_at_value(message_obj),
                    'created_at_date': self._created_at_date_label(message_obj),
                    'reply_to': self._serialize_reply_preview(message_obj),
                }
            )

            await self.channel_layer.group_send(
                self.room_group_name, 
                {
                    'type': 'update_seen', 
                    'message_id': message_obj.id,
                    'seen_by_others_ids': [],
                }
            )
            await self._broadcast_chat_list_update(message_obj)

    
    async def update_seen(self, event):
        message_id = event.get('message_id')
        seen_by_others_ids = event.get('seen_by_others_ids') or []

        await self.send(text_data=json.dumps({
            'message_id': message_id, 
            'seen_by_others_ids': seen_by_others_ids,
        }))



    async def chat_room_file(self, event):
        username = event.get('username')
        avatar_url = event.get('avatar_url') or ''
        online = event.get('online')
        file_name = event.get('file_name')
        file_data_type = event.get('file_data_type')
        file_url = event.get('file_url')
        file_id = event.get('file_id')
        seen_by = event.get('seen_by')
        created_at = event.get('created_at')
        created_at_date = event.get('created_at_date')
        reply_to = event.get('reply_to')

        await self.send(text_data=json.dumps({
            'file_name': file_name,
            'file_data_type': file_data_type,
            'file_url': file_url,
            'file_id': file_id,
            'is_deleted': False,
            'is_edited': False,
            'edited_at': '',
            'username': username,
            'avatar_url': avatar_url,
            'online': online,
            'seen_by': seen_by,
            'created_at': created_at,
            'created_at_date': created_at_date,
            'reply_to': reply_to,
        }))

        # When receiver is currently in room, mark the incoming file message as seen in realtime.
        if username and username != self.sender.username and file_id:
            seen_payload = await self._mark_message_seen_for_current_user(file_id)
            if seen_payload:
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'update_seen',
                        'message_id': seen_payload['message_id'],
                        'seen_by_others_ids': seen_payload['seen_by_others_ids'],
                    }
                )


    async def chat_room_message(self, event):
        message = event.get('message')
        delete_link = event.get('delete_link')
        username = event.get('username')
        avatar_url = event.get('avatar_url') or ''
        online = event.get('online')
        seen_by = event.get('seen_by')
        message_id = event.get('message_id')
        created_at = event.get('created_at')
        created_at_date = event.get('created_at_date')
        reply_to = event.get('reply_to')


        await self.send(text_data=json.dumps({
            'message': message,
            'is_deleted': False,
            'is_edited': False,
            'edited_at': '',
            'username': username,
            'avatar_url': avatar_url,
            'online': online,
            'seen_by': seen_by,
            'message_id': message_id, 
            'created_at': created_at,
            'created_at_date': created_at_date,
            'reply_to': reply_to,
        }))

        # When receiver is currently in room, mark the incoming text message as seen in realtime.
        if username and username != self.sender.username and message_id:
            seen_payload = await self._mark_message_seen_for_current_user(message_id)
            if seen_payload:
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'update_seen',
                        'message_id': seen_payload['message_id'],
                        'seen_by_others_ids': seen_payload['seen_by_others_ids'],
                    }
                )


    async def message_deleted(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message_deleted',
            'message_id': event.get('message_id'),
        }))

    async def message_edited(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message_edited',
            'message_id': event.get('message_id'),
            'message': event.get('message') or '',
            'is_edited': True,
            'edited_at': event.get('edited_at') or '',
        }))
    
    
        
    async def user_status(self, event):
        username = event.get('username')
        online = event.get('online')

        await self.send(text_data=json.dumps({
            'username': username,
            'online': online
        }))


    async def disconnect(self, code):
        # Get user status and change it to offline when disconnect happens  
        user_status, _ = await sync_to_async(UserStatus.objects.get_or_create)(user=self.sender)
        user_status.online = False
        await sync_to_async(user_status.save)()
            
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_status',
                'username': self.sender.username,
                'online': False
            }
        )
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )


class ChatListConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.user = user
        self.group_name = f'chat_list_user_{self.user.id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def chat_list_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_list_update',
            'room_slug': event.get('room_slug', ''),
            'room_type': event.get('room_type', ''),
            'message_id': event.get('message_id'),
            'sender_id': event.get('sender_id'),
        }))
