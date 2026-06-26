from django.db import models
from accounts.models import User
from django.utils import timezone
from django.contrib.postgres.fields import JSONField
from main.models import General




class UserBale(models.Model):
    bale_id = models.CharField(max_length=100, unique=True)
    is_premium = models.BooleanField(default=False)
    disconnect_count = models.IntegerField(default=0)

    def __str__(self):
        return self.bale_id


class WaitingUser(models.Model):
    user = models.OneToOneField(UserBale, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class PhoneWaiting(models.Model):
    """
    After user sends "/start", we ask them for phone number.
    The next text containing phone will be used to bind bale_id -> accounts.User.
    """
    user = models.OneToOneField(UserBale, on_delete=models.CASCADE, related_name='phone_waiting')
    created_at = models.DateTimeField(auto_now_add=True)


class BaleUserBinding(models.Model):
    """
    Bind bale_id (telegram-like) to an accounts.User via their phone number.
    """
    bale_user = models.OneToOneField(UserBale, on_delete=models.CASCADE, related_name='binding')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bale_bindings')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('user', 'bale_user')]


class RequestLog(General):
    method = models.CharField(max_length=6, default='POST', verbose_name='متد')
    url = models.URLField(max_length=500, verbose_name='آدرس URL')
    headers = models.JSONField(null=True, blank=True, verbose_name='هدرها')
    body = models.JSONField(null=True, blank=True, verbose_name='بدنه')
    status_code = models.PositiveIntegerField(null=True, blank=True, verbose_name='کد وضعیت')
    response = models.JSONField(null=True, blank=True, verbose_name='پاسخ')
    error_msg = models.TextField(null=True, blank=True, verbose_name='پیغام خطا')

    attempts = models.PositiveIntegerField(default=0, verbose_name='تعداد تلاش‌ها')
    last_attempt = models.DateTimeField(null=True, blank=True, verbose_name='آخرین تلاش')

    retryable = models.BooleanField(default=True, verbose_name='قابل تلاش مجدد')
    success = models.BooleanField(default=False, verbose_name='موفقیت')

    def __str__(self):
        return f"{self.method} {self.url} ({'✔️' if self.success else '❌'})"


    class Meta:
        verbose_name = 'درخواست های شکست خورده'
        verbose_name_plural = 'درخواست های شکست خورده'
        indexes  = [
            models.Index(fields=['url', 'method']),
            models.Index(fields=['status_code']),
        ]



class ChatSession(models.Model):
    user1 = models.ForeignKey(UserBale, on_delete=models.CASCADE, related_name='chat1')
    user2 = models.ForeignKey(UserBale, on_delete=models.CASCADE, related_name='chat2')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Message(models.Model):
    sender = models.ForeignKey(UserBale, on_delete=models.CASCADE, related_name='sent')
    receiver = models.ForeignKey(UserBale, on_delete=models.CASCADE, related_name='received')
    text = models.TextField()
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['created_at']),
        ]