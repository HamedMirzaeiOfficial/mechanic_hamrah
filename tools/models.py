from django.db import models
from django.utils.text import slugify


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


class PartCatalog(models.Model):
    CATEGORY_CHOICES = [
        ('oil', 'روغن و فیلتر روغن'),
        ('brake', 'ترمز'),
        ('filter', 'فیلتر'),
        ('spark', 'شمع و وایر'),
        ('belt', 'تسمه'),
        ('battery', 'باتری'),
        ('fluid', 'مایعات'),
        ('other', 'سایر'),
    ]

    name = models.CharField(max_length=200, verbose_name='نام قطعه')
    slug = models.SlugField(max_length=220, unique=True, verbose_name='اسلاگ')
    keywords = models.TextField(blank=True, verbose_name='کلیدواژه جستجو')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other', verbose_name='دسته')
    vehicle_models = models.CharField(max_length=300, blank=True, verbose_name='خودروهای سازگار')
    labor_price_min = models.PositiveIntegerField(default=0, verbose_name='حداقل دستمزد نصب')
    labor_price_max = models.PositiveIntegerField(default=0, verbose_name='حداکثر دستمزد نصب')
    torob_search_query = models.CharField(max_length=250, blank=True, verbose_name='عبارت جستجوی ترب')
    torob_prk = models.CharField(max_length=80, blank=True, verbose_name='کلید محصول ترب')
    torob_search_id = models.CharField(max_length=32, blank=True, verbose_name='شناسه جستجوی ترب')
    torob_product_name = models.CharField(max_length=300, blank=True, verbose_name='نام محصول در ترب')
    torob_product_url = models.URLField(blank=True, verbose_name='لینک محصول در ترب')
    torob_sync_error = models.CharField(max_length=500, blank=True, verbose_name='خطای آخرین همگام‌سازی')
    last_torob_sync_at = models.DateTimeField(null=True, blank=True, verbose_name='آخرین همگام‌سازی ترب')
    is_popular = models.BooleanField(default=False, verbose_name='پرجستجو')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'قطعه کاتالوگ'
        verbose_name_plural = 'کاتالوگ قطعات'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name, allow_unicode=True) or 'part'
            self.slug = base[:200]
        super().save(*args, **kwargs)


class PartStoreQuote(models.Model):
    SOURCE_CHOICES = [
        ('manual', 'دستی'),
        ('torob', 'ترب'),
    ]

    part = models.ForeignKey(
        PartCatalog,
        on_delete=models.CASCADE,
        related_name='quotes',
        verbose_name='قطعه',
    )
    store_key = models.CharField(max_length=80, verbose_name='شناسه فروشگاه')
    store_name = models.CharField(max_length=120, verbose_name='نام فروشگاه')
    product_title = models.CharField(max_length=300, blank=True, verbose_name='عنوان محصول')
    price = models.PositiveIntegerField(verbose_name='قیمت (تومان)')
    product_url = models.URLField(verbose_name='لینک محصول')
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='manual', verbose_name='منبع')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    last_synced_at = models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')

    class Meta:
        verbose_name = 'قیمت فروشگاه'
        verbose_name_plural = 'قیمت‌های فروشگاه'
        constraints = [
            models.UniqueConstraint(
                fields=['part', 'store_key'],
                name='tools_part_store_quote_unique',
            ),
        ]
        ordering = ['price']

    def __str__(self):
        return f'{self.part.name} · {self.store_name} · {self.price:,}'
