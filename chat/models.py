from typing import Iterable, Optional
from django.db import models
from jalali_date import datetime2jalali
from accounts.models import User
from django.utils.text import slugify
from unidecode import unidecode
from django.shortcuts import reverse
from django.core.validators import FileExtensionValidator
from datetime import datetime, timedelta
from django.utils import timezone

# ----------------------- General Models  -----------------------
class General(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ ویرایش')

    class Meta:
        abstract = True

    def get_created_at(self):
        return datetime2jalali(self.created_at).strftime('%H:%M - %Y/%m/%d')
    get_created_at.short_description = 'تاریخ ایجاد'

    def get_updated_at(self):
        return datetime2jalali(self.updated_at).strftime('%H:%M - %Y/%m/%d')
    get_updated_at.short_description = 'آخرین بروزرسانی'

    def get_created_at__date(self):
        today = datetime.today().date()
        if self.created_at.date() == today:
            return "امروز"
        elif self.created_at.date() == today - timedelta(days=1):
            return "دیروز"
        return datetime2jalali(self.created_at).strftime('%Y/%m/%d')
    
    def get_smart_created_at(self):
        now = timezone.localtime().now().astimezone()
        time = now - self.created_at
        seconds = time.seconds
        minutes = int(seconds / 60)
        hours = int(minutes / 60)
        days = time.days

        if hours > 1 or days > 0:
           return self.get_created_at()
        
        elif hours > 0:
            return f"{hours} ساعت پیش"

        elif minutes > 0:
            return f"{minutes} دقیقه پیش"

        else:
            return "به تازگی"

            
# ----------------------- end General Models  -----------------------
class UserStatus(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='status', verbose_name='کاربر')
    online = models.BooleanField(default=False, verbose_name='وضعیت آنلاین بودن')

    def is_online(self):
        return self.online


class ChatRoom(General):
    name = models.CharField(max_length=100, verbose_name='نام گروه')
    slug = models.SlugField(max_length=225, unique=True, verbose_name='اسلاگ', blank=True, null=True)
    creator = models.ForeignKey(User, related_name='chat_rooms_creator', on_delete=models.CASCADE, blank=True, null=True)
    users = models.ManyToManyField(User, related_name='chat_rooms', verbose_name='کاربران')
    type = models.CharField(max_length=100, choices=(('PRIVATE', 'چت دونفره'), ('GROUP', 'گروه')), null=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        super(ChatRoom, self).save(*args, **kwargs)
        if not self.slug:
            print('no slug')
            if self.type == 'PRIVATE':
                print('is pv')
                self.slug = self.name
            else:
                print(self.type)
                # Transliterate Persian characters to English
                slug_name = unidecode(self.name)
                self.slug = slugify(slug_name)
            
    
    def get_absolute_url(self):
        if self.type == 'PRIVATE':
            return reverse('chat:private_room', args=[str(self.slug)])
        else:
            return reverse('chat:group_room', args=[str(self.slug)])

    class Meta:
        index_together = (('name', 'slug'), )
    

class Message(General):
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, verbose_name='گروه', related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='فرستنده پیام')
    message = models.TextField(verbose_name='متن پیام', blank=True, null=True)
    is_pinned = models.BooleanField(default=False, verbose_name='پین شده')
    file = models.FileField(upload_to='chat_files/', null=True, blank=True, verbose_name='فایل',
                            validators=[FileExtensionValidator(['pdf', 'dock', 'txt', 
                                                                'jpg', 'png', 'gif'])]
                            )
    file_data_type = models.CharField(max_length=20, null=True, blank=True, verbose_name='نوع فایل آپلود شده')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='زمان ارسال')
    seen_by = models.ManyToManyField(User, related_name='seen_messages', blank=True, verbose_name='بازدیدها')
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='پاسخ به')
    is_deleted = models.BooleanField(default=False, verbose_name='حذف شده')
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name='زمان حذف')
    is_edited = models.BooleanField(default=False, verbose_name='ویرایش شده')
    edited_at = models.DateTimeField(null=True, blank=True, verbose_name='زمان ویرایش')

    def __str__(self):
        if self.message:
            return self.message
        else:
            return str(self.file)
    
    @property
    def get_short_message(self):
        if self.message:
            return self.message[:100]        
        return '--'
    
    @property
    def get_file_name(self):
        return self.file.name.split('chat_files/')[1]

    def get_edited_at(self):
        if not self.edited_at:
            return ''
        return datetime2jalali(self.edited_at).strftime('%H:%M - %Y/%m/%d')
    get_edited_at.short_description = 'زمان ویرایش'
    

class Notification(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_notifications')
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)


class MessageReminder(General):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reminders')
    count = models.PositiveIntegerField()
    sms_sent = models.PositiveIntegerField()

    class Meta:
        ordering = ('-created_at', )


class MessageSeenLog(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='seen_logs')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_seen_logs')
    seen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('message', 'user')