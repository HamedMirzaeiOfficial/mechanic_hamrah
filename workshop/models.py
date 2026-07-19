from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django_jalali.db import models as jmodels


class BusinessCategory(models.Model):
    slug = models.SlugField(max_length=40, unique=True, verbose_name='شناسه')
    title = models.CharField(max_length=80, verbose_name='عنوان')
    icon = models.CharField(max_length=40, blank=True, default='fa-store', verbose_name='آیکون')
    ordering = models.PositiveSmallIntegerField(default=0, verbose_name='ترتیب')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'دسته کسب‌وکار'
        verbose_name_plural = 'دسته‌های کسب‌وکار'
        ordering = ('ordering', 'title')

    def __str__(self):
        return self.title



class Workshop(models.Model):
    SERVICE_OIL = 'oil'
    SERVICE_MECHANIC = 'mechanic'
    SERVICE_BOTH = 'both'
    SERVICE_CHOICES = [
        (SERVICE_OIL, 'تعویض روغن'),
        (SERVICE_MECHANIC, 'مکانیک عمومی'),
        (SERVICE_BOTH, 'هر دو'),
    ]
    TIER_BASIC = 'basic'
    TIER_FEATURED = 'featured'
    LISTING_TIER_CHOICES = [
        (TIER_BASIC, 'عادی'),
        (TIER_FEATURED, 'ویژه'),
    ]

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='workshop',
        verbose_name='صاحب کارگاه',
    )
    name = models.CharField(max_length=120, verbose_name='نام کارگاه')
    phone = models.CharField(max_length=11, verbose_name='تلفن تماس')
    city = models.CharField(max_length=80, blank=True, verbose_name='شهر')
    address = models.TextField(blank=True, verbose_name='آدرس')
    working_hours = models.CharField(max_length=80, blank=True, verbose_name='ساعات کاری')
    service_type = models.CharField(
        max_length=20, choices=SERVICE_CHOICES, default=SERVICE_BOTH, verbose_name='نوع خدمات',
    )
    categories = models.ManyToManyField(
        BusinessCategory,
        blank=True,
        related_name='workshops',
        verbose_name='دسته‌های کسب‌وکار',
    )
    listing_tier = models.CharField(
        max_length=20, choices=LISTING_TIER_CHOICES, default=TIER_BASIC, verbose_name='سطح معرفی',
    )
    is_featured = models.BooleanField(default=False, verbose_name='لیست ویژه')
    featured_until = models.DateTimeField(null=True, blank=True, verbose_name='پایان لیست ویژه')
    average_rating = models.DecimalField(
        max_digits=3, decimal_places=2, default=0, verbose_name='میانگین امتیاز',
    )
    review_count = models.PositiveIntegerField(default=0, verbose_name='تعداد نظر')
    public_slug = models.SlugField(
        max_length=60, unique=True, blank=True, null=True, allow_unicode=True,
        verbose_name='اسلاگ صفحه عمومی',
    )
    onboarding_completed = models.BooleanField(default=False, verbose_name='آنبوردینگ تکمیل شده')
    onboarding_invite_sent = models.BooleanField(default=False, verbose_name='دعوت مشتری انجام شده')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')

    class Meta:
        verbose_name = 'کارگاه'
        verbose_name_plural = 'کارگاه‌ها'

    def __str__(self):
        return self.name

    def category_labels_display(self):
        labels = list(
            self.categories.filter(is_active=True).order_by('ordering', 'title').values_list('title', flat=True)
        )
        if labels:
            return '، '.join(labels)
        return self.get_service_type_display()


class WorkshopCustomer(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='customers', verbose_name='کارگاه',
    )
    full_name = models.CharField(max_length=120, verbose_name='نام مشتری')
    phone = models.CharField(max_length=11, verbose_name='تلفن')
    notes = models.TextField(blank=True, verbose_name='یادداشت')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    segments = models.ManyToManyField(
        'WorkshopCustomerSegment',
        blank=True,
        related_name='customers',
        verbose_name='دسته‌های مشتری',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'مشتری کارگاه'
        verbose_name_plural = 'مشتریان کارگاه'
        ordering = ('-created_at',)
        unique_together = ('workshop', 'phone')

    def __str__(self):
        return self.full_name


class Vehicle(models.Model):
    customer = models.ForeignKey(
        WorkshopCustomer, on_delete=models.CASCADE, related_name='vehicles', verbose_name='مشتری',
    )
    customer_vehicle = models.ForeignKey(
        'accounts.CustomerVehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workshop_records',
        verbose_name='خودرو ثبت‌شده مشتری',
    )
    plate = models.CharField(max_length=20, verbose_name='پلاک')
    brand = models.CharField(max_length=60, verbose_name='برند')
    model = models.CharField(max_length=60, verbose_name='مدل')
    year = models.PositiveSmallIntegerField(verbose_name='سال ساخت')
    current_km = models.PositiveIntegerField(default=0, verbose_name='کیلومتر فعلی')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'خودرو'
        verbose_name_plural = 'خودروها'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.plate} — {self.brand} {self.model}'



class VehicleServicePlan(models.Model):
    SERVICE_OIL = 'oil'
    SERVICE_AIR_FILTER = 'air_filter'
    SERVICE_OIL_FILTER = 'oil_filter'
    SERVICE_BRAKE = 'brake'
    SERVICE_SPARK = 'spark'
    SERVICE_TIRE = 'tire'
    SERVICE_BATTERY = 'battery'
    SERVICE_COOLANT = 'coolant'
    SERVICE_TIMING = 'timing'
    SERVICE_GEARBOX = 'gearbox_oil'
    SERVICE_OTHER = 'other'
    SERVICE_CHOICES = [
        (SERVICE_OIL, 'تعویض روغن'),
        (SERVICE_OIL_FILTER, 'فیلتر روغن'),
        (SERVICE_AIR_FILTER, 'فیلتر هوا'),
        (SERVICE_BRAKE, 'لنت و ترمز'),
        (SERVICE_SPARK, 'شمع'),
        (SERVICE_TIRE, 'تایر و بالانس'),
        (SERVICE_BATTERY, 'باتری'),
        (SERVICE_COOLANT, 'ضدیخ'),
        (SERVICE_TIMING, 'تسمه تایم'),
        (SERVICE_GEARBOX, 'روغن گیربکس'),
        (SERVICE_OTHER, 'سایر'),
    ]

    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name='service_plans', verbose_name='خودرو',
    )
    service_type = models.CharField(max_length=30, choices=SERVICE_CHOICES, verbose_name='نوع سرویس')
    custom_title = models.CharField(max_length=120, blank=True, verbose_name='عنوان سفارشی')
    interval_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='فاصله (کیلومتر)')
    interval_months = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='فاصله (ماه)')
    last_service_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='کیلومتر آخرین سرویس')
    last_service_date = jmodels.jDateField(null=True, blank=True, verbose_name='تاریخ آخرین سرویس')
    next_due_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='کیلومتر سررسید')
    next_due_date = jmodels.jDateField(null=True, blank=True, verbose_name='تاریخ سررسید')
    notes = models.TextField(blank=True, verbose_name='یادداشت')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'برنامه سرویس خودرو'
        verbose_name_plural = 'برنامه‌های سرویس خودرو'
        ordering = ('service_type', 'id')

    def __str__(self):
        return self.display_title

    @property
    def display_title(self):
        if self.service_type == self.SERVICE_OTHER and self.custom_title:
            return self.custom_title
        return self.get_service_type_display()

    def recalculate_due(self):
        if self.last_service_km and self.interval_km:
            self.next_due_km = self.last_service_km + self.interval_km
        if self.last_service_date and self.interval_months:
            try:
                self.next_due_date = self.last_service_date + timedelta(days=self.interval_months * 30)
            except (TypeError, OverflowError):
                pass

    def save(self, *args, **kwargs):
        self.recalculate_due()
        super().save(*args, **kwargs)



class Invoice(models.Model):
    STATUS_PAID = 'paid'
    STATUS_PENDING = 'pending'
    STATUS_CHOICES = [
        (STATUS_PAID, 'پرداخت‌شده'),
        (STATUS_PENDING, 'در انتظار'),
    ]

    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='invoices', verbose_name='کارگاه',
    )
    customer = models.ForeignKey(
        WorkshopCustomer, on_delete=models.CASCADE, related_name='invoices', verbose_name='مشتری',
    )
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='invoices', verbose_name='خودرو',
    )
    invoice_number = models.CharField(max_length=20, verbose_name='شماره فاکتور')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PAID)
    total_amount = models.PositiveIntegerField(default=0, verbose_name='مبلغ کل (تومان)')
    notes = models.TextField(blank=True, verbose_name='توضیحات')
    share_token = models.CharField(
        max_length=48, blank=True, db_index=True, verbose_name='توکن اشتراک عمومی',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ صدور')

    class Meta:
        verbose_name = 'فاکتور'
        verbose_name_plural = 'فاکتورها'
        ordering = ('-created_at',)
        unique_together = ('workshop', 'invoice_number')

    def __str__(self):
        return self.invoice_number


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE, related_name='items', verbose_name='فاکتور',
    )
    title = models.CharField(max_length=120, verbose_name='شرح')
    quantity = models.PositiveSmallIntegerField(default=1, verbose_name='تعداد')
    unit_price = models.PositiveIntegerField(verbose_name='قیمت واحد (تومان)')

    class Meta:
        verbose_name = 'قلم فاکتور'
        verbose_name_plural = 'اقلام فاکتور'

    def __str__(self):
        return self.title

    @property
    def line_total(self):
        return self.quantity * self.unit_price



class WorkshopExpense(models.Model):
    CATEGORY_RENT = 'rent'
    CATEGORY_UTILITIES = 'utilities'
    CATEGORY_PARTS = 'parts'
    CATEGORY_SALARY = 'salary'
    CATEGORY_TOOLS = 'tools'
    CATEGORY_MARKETING = 'marketing'
    CATEGORY_OTHER = 'other'
    CATEGORY_CHOICES = [
        (CATEGORY_RENT, 'اجاره / رهن'),
        (CATEGORY_UTILITIES, 'آب، برق، گاز'),
        (CATEGORY_PARTS, 'خرید قطعه'),
        (CATEGORY_SALARY, 'حقوق و دستمزد'),
        (CATEGORY_TOOLS, 'ابزار و تجهیزات'),
        (CATEGORY_MARKETING, 'تبلیغات'),
        (CATEGORY_OTHER, 'سایر'),
    ]

    PAYMENT_CASH = 'cash'
    PAYMENT_CARD = 'card'
    PAYMENT_TRANSFER = 'transfer'
    PAYMENT_OTHER = 'other'
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, 'نقدی'),
        (PAYMENT_CARD, 'کارتخوان'),
        (PAYMENT_TRANSFER, 'انتقال بانکی'),
        (PAYMENT_OTHER, 'سایر'),
    ]

    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='expenses', verbose_name='کارگاه',
    )
    title = models.CharField(max_length=160, verbose_name='عنوان')
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
    amount = models.PositiveIntegerField(verbose_name='مبلغ (تومان)')
    expense_date = models.DateField(verbose_name='تاریخ هزینه')
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_CASH, verbose_name='روش پرداخت',
    )
    vendor = models.CharField(max_length=120, blank=True, verbose_name='فروشنده / طرف حساب')
    notes = models.TextField(blank=True, verbose_name='توضیحات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'هزینه کارگاه'
        verbose_name_plural = 'هزینه‌های کارگاه'
        ordering = ('-expense_date', '-created_at')

    def __str__(self):
        return f'{self.title} — {self.amount:,}'


class WorkshopReview(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='reviews', verbose_name='کارگاه',
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='workshop_reviews',
        verbose_name='مشتری',
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='امتیاز',
    )
    comment = models.TextField(blank=True, verbose_name='نظر')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'نظر مشتری'
        verbose_name_plural = 'نظرات مشتریان'
        ordering = ('-created_at',)
        constraints = [
            models.UniqueConstraint(
                fields=['workshop', 'customer'],
                name='workshop_review_unique_per_customer',
            ),
        ]

    def __str__(self):
        return f'{self.workshop.name} — {self.rating}'



class ServiceReminder(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='reminders', verbose_name='کارگاه',
    )
    customer = models.ForeignKey(
        WorkshopCustomer, on_delete=models.CASCADE, null=True, blank=True,
        related_name='reminders', verbose_name='مشتری',
    )
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, null=True, blank=True,
        related_name='reminders', verbose_name='خودرو',
    )
    title = models.CharField(max_length=120, verbose_name='عنوان')
    due_date = jmodels.jDateField(null=True, blank=True, verbose_name='تاریخ سررسید')
    due_km = models.PositiveIntegerField(null=True, blank=True, verbose_name='کیلومتر سررسید')
    is_completed = models.BooleanField(default=False, verbose_name='انجام شده')
    last_notified_at = models.DateTimeField(null=True, blank=True, verbose_name='آخرین اعلان')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'یادآور سرویس'
        verbose_name_plural = 'یادآورهای سرویس'
        ordering = ('due_date', 'due_km')

    def __str__(self):
        return self.title



class WorkshopAppointment(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_REJECTED = 'rejected'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار تأیید'),
        (STATUS_CONFIRMED, 'تأیید شده'),
        (STATUS_REJECTED, 'رد شده'),
        (STATUS_COMPLETED, 'انجام شده'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]
    SERVICE_OIL = 'oil'
    SERVICE_BRAKE = 'brake'
    SERVICE_DIAG = 'diag'
    SERVICE_GENERAL = 'general'
    SERVICE_OTHER = 'other'
    SERVICE_CHOICES = [
        (SERVICE_OIL, 'تعویض روغن'),
        (SERVICE_BRAKE, 'ترمز و لنت'),
        (SERVICE_DIAG, 'دیاگ و عیب‌یابی'),
        (SERVICE_GENERAL, 'تعمیرات عمومی'),
        (SERVICE_OTHER, 'سایر'),
    ]

    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='appointments', verbose_name='کارگاه',
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='workshop_appointments',
        verbose_name='مشتری',
        null=True,
        blank=True,
    )
    guest_name = models.CharField(max_length=120, blank=True, verbose_name='نام مهمان')
    guest_phone = models.CharField(max_length=11, blank=True, verbose_name='موبایل مهمان')
    customer_vehicle = models.ForeignKey(
        'accounts.CustomerVehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
        verbose_name='خودرو',
    )
    service_type = models.CharField(
        max_length=20, choices=SERVICE_CHOICES, default=SERVICE_GENERAL, verbose_name='نوع خدمت',
    )
    preferred_date = jmodels.jDateField(verbose_name='تاریخ درخواستی')
    preferred_time = models.CharField(max_length=10, blank=True, verbose_name='ساعت درخواستی')
    notes = models.TextField(blank=True, verbose_name='توضیحات مشتری')
    workshop_notes = models.TextField(blank=True, verbose_name='یادداشت کارگاه')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name='وضعیت',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'نوبت کارگاه'
        verbose_name_plural = 'نوبت‌های کارگاه'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.workshop.name} — {self.get_service_type_display()}'



class WorkshopCustomerSegment(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='customer_segments', verbose_name='کارگاه',
    )
    name = models.CharField(max_length=60, verbose_name='نام دسته')
    description = models.TextField(blank=True, verbose_name='توضیح')
    color = models.CharField(max_length=7, blank=True, default='#2563eb', verbose_name='رنگ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'دسته مشتری'
        verbose_name_plural = 'دسته‌های مشتری'
        ordering = ('name',)
        constraints = [
            models.UniqueConstraint(fields=['workshop', 'name'], name='workshop_customer_segment_unique'),
        ]

    def __str__(self):
        return self.name



class WorkshopSmsConfig(models.Model):
    PROVIDER_KAVENEGAR = 'kavenegar'
    PROVIDER_MELIPAYAMAK = 'melipayamak'
    PROVIDER_SMSIR = 'smsir'
    PROVIDER_IPPANEL = 'ippanel'
    PROVIDER_CHOICES = [
        (PROVIDER_KAVENEGAR, 'کاوه‌نگار'),
        (PROVIDER_MELIPAYAMAK, 'ملی‌پیامک'),
        (PROVIDER_SMSIR, 'SMS.ir'),
        (PROVIDER_IPPANEL, 'IPPanel'),
    ]

    workshop = models.OneToOneField(
        Workshop, on_delete=models.CASCADE, related_name='sms_config', verbose_name='کارگاه',
    )
    provider = models.CharField(
        max_length=20, choices=PROVIDER_CHOICES, default=PROVIDER_KAVENEGAR, verbose_name='پنل پیامک',
    )
    api_key = models.CharField(max_length=120, blank=True, verbose_name='کلید API')
    api_secret = models.CharField(max_length=120, blank=True, verbose_name='رمز / Secret')
    username = models.CharField(max_length=80, blank=True, verbose_name='نام کاربری')
    sender_line = models.CharField(max_length=20, blank=True, verbose_name='خط ارسال')
    is_enabled = models.BooleanField(default=False, verbose_name='فعال')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'تنظیمات پیامک کارگاه'
        verbose_name_plural = 'تنظیمات پیامک کارگاه‌ها'

    def __str__(self):
        return f'{self.workshop.name} — {self.get_provider_display()}'

    def has_credentials(self):
        if self.provider == self.PROVIDER_MELIPAYAMAK:
            return bool(self.username and self.api_secret)
        if self.provider in (self.PROVIDER_SMSIR, self.PROVIDER_IPPANEL):
            return bool(self.api_key)
        return bool(self.api_key)

    def masked_api_key(self):
        if not self.api_key:
            return ''
        if len(self.api_key) <= 4:
            return '****'
        return f'{"*" * (len(self.api_key) - 4)}{self.api_key[-4:]}'


class WorkshopSmsSubscription(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار پرداخت'),
        (STATUS_ACTIVE, 'فعال'),
        (STATUS_EXPIRED, 'منقضی'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]

    workshop = models.OneToOneField(
        Workshop, on_delete=models.CASCADE, related_name='sms_subscription', verbose_name='کارگاه',
    )
    plan_id = models.CharField(max_length=40, verbose_name='شناسه پلن')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name='وضعیت',
    )
    monthly_sms_limit = models.PositiveIntegerField(verbose_name='سقف ماهانه')
    monthly_price = models.PositiveIntegerField(verbose_name='قیمت ماهانه (تومان)')
    paid_until = models.DateField(null=True, blank=True, verbose_name='پرداخت تا تاریخ')
    activated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ فعال‌سازی')
    payment_note = models.CharField(max_length=200, blank=True, verbose_name='یادداشت پرداخت')
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ درخواست')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'اشتراک پیامک کارگاه'
        verbose_name_plural = 'اشتراک‌های پیامک کارگاه‌ها'

    def __str__(self):
        return f'{self.workshop.name} — {self.plan_id} ({self.get_status_display()})'

    def is_active(self):
        from django.utils import timezone
        if self.status != self.STATUS_ACTIVE:
            return False
        if self.paid_until and self.paid_until < timezone.localdate():
            return False
        return True


class WorkshopSmsLog(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name='sms_logs', verbose_name='کارگاه',
    )
    phone = models.CharField(max_length=11, verbose_name='موبایل')
    subject = models.CharField(max_length=60, verbose_name='موضوع')
    message = models.TextField(verbose_name='متن پیام')
    is_sent = models.BooleanField(default=False, verbose_name='ارسال شده')
    reminder = models.ForeignKey(
        ServiceReminder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sms_logs', verbose_name='یادآور',
    )
    appointment = models.ForeignKey(
        WorkshopAppointment, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sms_logs', verbose_name='نوبت',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'لاگ پیامک کارگاه'
        verbose_name_plural = 'لاگ‌های پیامک کارگاه'
        ordering = ('-created_at',)



class GrowthFunnelEvent(models.Model):
    EVENT_INVITE_OPEN = 'invite_open'
    EVENT_REGISTER_REF = 'register_with_ref'
    EVENT_BOOK_REQUEST = 'book_request'
    EVENT_REVIEW_SUBMIT = 'review_submit'
    EVENT_AI_SYMPTOM = 'ai_symptom'
    EVENT_AI_SERVICE_BOOK = 'ai_service_book'
    EVENT_AI_OBD = 'ai_obd'
    EVENT_CHOICES = [
        (EVENT_INVITE_OPEN, 'باز کردن دعوت'),
        (EVENT_REGISTER_REF, 'ثبت‌نام با دعوت'),
        (EVENT_BOOK_REQUEST, 'درخواست نوبت'),
        (EVENT_REVIEW_SUBMIT, 'ثبت نظر'),
        (EVENT_AI_SYMPTOM, 'دستیار علائم'),
        (EVENT_AI_SERVICE_BOOK, 'توضیح دفترچه سرویس'),
        (EVENT_AI_OBD, 'راهنمای OBD / چراغ'),
    ]

    event = models.CharField(max_length=40, choices=EVENT_CHOICES, db_index=True, verbose_name='رویداد')
    workshop = models.ForeignKey(
        Workshop, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='funnel_events', verbose_name='کارگاه',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='growth_funnel_events', verbose_name='کاربر',
    )
    metadata = models.JSONField(default=dict, blank=True, verbose_name='جزئیات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان')

    class Meta:
        verbose_name = 'رویداد قیف رشد'
        verbose_name_plural = 'رویدادهای قیف رشد'
        ordering = ('-created_at',)
