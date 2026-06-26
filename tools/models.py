from django.db import models


class OnlineServicePrice(models.Model):
    VEHICLE_CHOICES = [
        ('sedan', 'سدان'),
        ('hatchback', 'هاچ‌بک'),
        ('suv', 'شاسی‌بلند'),
        ('pickup', 'وانت / پیکاپ'),
    ]
    SERVICE_CHOICES = [
        ('oil', 'تعویض روغن و فیلتر'),
        ('brake', 'لنت ترمز'),
        ('filter', 'فیلتر هوا'),
        ('spark', 'شمع و وایر'),
    ]

    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, verbose_name='نوع خودرو')
    service_type = models.CharField(max_length=20, choices=SERVICE_CHOICES, verbose_name='نوع سرویس')
    parts_price_min = models.PositiveIntegerField(verbose_name='حداقل قیمت قطعه آنلاین (تومان)')
    parts_price_max = models.PositiveIntegerField(verbose_name='حداکثر قیمت قطعه آنلاین (تومان)')
    labor_price_min = models.PositiveIntegerField(verbose_name='حداقل دستمزد (تومان)')
    labor_price_max = models.PositiveIntegerField(verbose_name='حداکثر دستمزد (تومان)')
    source_name = models.CharField(max_length=120, default='ترب · دیجی‌کالا', verbose_name='منبع قیمت')
    source_url = models.URLField(blank=True, verbose_name='لینک منبع')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    last_synced_at = models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')

    class Meta:
        verbose_name = 'قیمت آنلاین سرویس'
        verbose_name_plural = 'قیمت‌های آنلاین سرویس'
        constraints = [
            models.UniqueConstraint(
                fields=['vehicle_type', 'service_type'],
                name='tools_online_service_price_unique',
            ),
        ]
        ordering = ['vehicle_type', 'service_type']

    def __str__(self):
        return f'{self.get_vehicle_type_display()} · {self.get_service_type_display()}'

    @property
    def total_min(self):
        return self.parts_price_min + self.labor_price_min

    @property
    def total_max(self):
        return self.parts_price_max + self.labor_price_max

    @property
    def total_avg(self):
        return (self.total_min + self.total_max) // 2
