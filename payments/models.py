from django.conf import settings
from django.db import models


class Payment(models.Model):
    PURPOSE_GPS = 'gps_order'
    PURPOSE_SMS = 'sms_subscription'
    PURPOSE_FEATURED = 'featured_upgrade'
    PURPOSE_STARTER = 'starter_pack'
    PURPOSE_CHOICES = [
        (PURPOSE_GPS, 'سفارش GPS'),
        (PURPOSE_SMS, 'اشتراک پیامک'),
        (PURPOSE_FEATURED, 'لیست ویژه کارگاه'),
        (PURPOSE_STARTER, 'پکیج شروع کارگاه'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_REDIRECTED = 'redirected'
    STATUS_PAID = 'paid'
    STATUS_FAILED = 'failed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار'),
        (STATUS_REDIRECTED, 'هدایت به درگاه'),
        (STATUS_PAID, 'پرداخت‌شده'),
        (STATUS_FAILED, 'ناموفق'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='کاربر',
    )
    purpose = models.CharField(max_length=40, choices=PURPOSE_CHOICES, verbose_name='هدف')
    object_id = models.PositiveIntegerField(verbose_name='شناسه شیء مرتبط')
    amount = models.PositiveIntegerField(verbose_name='مبلغ (تومان)')
    description = models.CharField(max_length=255, verbose_name='توضیح')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name='وضعیت',
    )
    authority = models.CharField(max_length=64, blank=True, db_index=True, verbose_name='Authority')
    ref_id = models.CharField(max_length=64, blank=True, verbose_name='کد پیگیری')
    gateway = models.CharField(max_length=40, default='zarinpal', verbose_name='درگاه')
    metadata = models.JSONField(default=dict, blank=True, verbose_name='متادیتا')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='زمان پرداخت')

    class Meta:
        verbose_name = 'پرداخت'
        verbose_name_plural = 'پرداخت‌ها'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.get_purpose_display()} #{self.object_id} — {self.amount}'
