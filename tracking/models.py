import secrets

from django.conf import settings
from django.db import models


class GpsProduct(models.Model):
    name = models.CharField(max_length=120, verbose_name='نام محصول')
    slug = models.SlugField(unique=True, verbose_name='اسلاگ')
    description = models.TextField(verbose_name='توضیحات')
    price = models.PositiveIntegerField(verbose_name='قیمت (تومان)')
    monthly_fee = models.PositiveIntegerField(default=0, verbose_name='هزینه ماهانه (تومان)')
    features = models.TextField(blank=True, verbose_name='ویژگی‌ها (هر خط یک مورد)')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')

    class Meta:
        verbose_name = 'محصول GPS'
        verbose_name_plural = 'محصولات GPS'
        ordering = ('price', 'name')

    def __str__(self):
        return self.name

    @property
    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]


class GpsOrder(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_SHIPPED = 'shipped'
    STATUS_INSTALLED = 'installed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار بررسی'),
        (STATUS_CONFIRMED, 'تأیید شده'),
        (STATUS_SHIPPED, 'ارسال شده'),
        (STATUS_INSTALLED, 'نصب و فعال'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gps_orders',
        verbose_name='کاربر',
    )
    product = models.ForeignKey(
        GpsProduct, on_delete=models.PROTECT, related_name='orders', verbose_name='محصول',
    )
    customer_vehicle = models.ForeignKey(
        'accounts.CustomerVehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gps_orders',
        verbose_name='خودرو مشتری',
    )
    workshop_vehicle = models.ForeignKey(
        'workshop.Vehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gps_orders',
        verbose_name='خودرو کارگاه',
    )
    quantity = models.PositiveSmallIntegerField(default=1, verbose_name='تعداد')
    contact_name = models.CharField(max_length=120, verbose_name='نام گیرنده')
    contact_phone = models.CharField(max_length=11, verbose_name='تلفن تماس')
    delivery_address = models.TextField(verbose_name='آدرس تحویل')
    notes = models.TextField(blank=True, verbose_name='توضیحات')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    total_price = models.PositiveIntegerField(verbose_name='مبلغ کل (تومان)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')

    class Meta:
        verbose_name = 'سفارش GPS'
        verbose_name_plural = 'سفارش‌های GPS'
        ordering = ('-created_at',)

    def __str__(self):
        return f'سفارش #{self.pk} — {self.user}'


class GpsDevice(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار فعال‌سازی'),
        (STATUS_ACTIVE, 'فعال'),
        (STATUS_INACTIVE, 'غیرفعال'),
    ]

    order = models.ForeignKey(
        GpsOrder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='devices', verbose_name='سفارش',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gps_devices',
        verbose_name='مالک',
    )
    product = models.ForeignKey(
        GpsProduct, on_delete=models.PROTECT, related_name='devices', verbose_name='محصول',
    )
    customer_vehicle = models.ForeignKey(
        'accounts.CustomerVehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gps_devices',
        verbose_name='خودرو مشتری',
    )
    workshop_vehicle = models.ForeignKey(
        'workshop.Vehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gps_devices',
        verbose_name='خودرو کارگاه',
    )
    imei = models.CharField(max_length=20, unique=True, verbose_name='IMEI')
    serial_number = models.CharField(max_length=40, blank=True, verbose_name='سریال')
    api_token = models.CharField(max_length=64, unique=True, editable=False, verbose_name='توکن API')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    last_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    last_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    last_speed_kmh = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    last_odometer_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='آخرین کیلومتر')
    last_seen_at = models.DateTimeField(null=True, blank=True, verbose_name='آخرین ارتباط')
    activated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ فعال‌سازی')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'دستگاه GPS'
        verbose_name_plural = 'دستگاه‌های GPS'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.imei} ({self.get_status_display()})'

    def save(self, *args, **kwargs):
        if not self.api_token:
            self.api_token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    @property
    def vehicle_label(self):
        if self.customer_vehicle_id:
            v = self.customer_vehicle
            return f'{v.brand} {v.model} — {v.plate}'
        if self.workshop_vehicle_id:
            v = self.workshop_vehicle
            return f'{v.brand} {v.model} — {v.plate}'
        return 'بدون خودرو'


class GpsTelemetry(models.Model):
    device = models.ForeignKey(
        GpsDevice, on_delete=models.CASCADE, related_name='telemetry', verbose_name='دستگاه',
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name='عرض جغرافیایی')
    longitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name='طول جغرافیایی')
    speed_kmh = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name='سرعت')
    heading = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='جهت')
    odometer_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='کیلومتر')
    recorded_at = models.DateTimeField(verbose_name='زمان ثبت دستگاه')
    raw_payload = models.JSONField(default=dict, blank=True, verbose_name='داده خام')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان دریافت')

    class Meta:
        verbose_name = 'داده GPS'
        verbose_name_plural = 'داده‌های GPS'
        ordering = ('-recorded_at',)
        indexes = [
            models.Index(fields=['device', '-recorded_at']),
        ]

    def __str__(self):
        return f'{self.device.imei} @ {self.recorded_at}'
