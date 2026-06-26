from django.db import models
from django.urls import reverse
from work.models import TimeGeneral
from jalali_date import datetime2jalali, date2jalali
import os



class Line(TimeGeneral):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='crm_lines',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True, verbose_name="عنوان لاین")

    class Meta:
        verbose_name = 'لاین'
        verbose_name_plural = 'لاین‌ها'
        ordering = ('-created_at', )
        constraints = [
            models.UniqueConstraint(fields=['org', 'title'], name='crm_line_org_title_unique'),
        ]

    def __str__(self):
        return self.title


class IntroductionType(TimeGeneral):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='crm_introduction_types',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True, verbose_name="عنوان نحوه آشنایی")

    class Meta:
        verbose_name = 'نحوه آشنایی'
        verbose_name_plural = 'نحوه آشنایی‌ها'
        ordering = ('-created_at', )
        constraints = [
            models.UniqueConstraint(fields=['org', 'title'], name='crm_intro_type_org_title_unique'),
        ]
    
    def __str__(self):
        return self.title


class ProductCategory(TimeGeneral):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='crm_product_categories',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True, verbose_name="عنوان دسته محصول")

    class Meta:
        verbose_name = 'دسته محصول'
        verbose_name_plural = 'دسته بندی محصولات'
        ordering = ('-created_at', )

    def __str__(self):
        return self.title


class Product(TimeGeneral):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='crm_products',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True, verbose_name="عنوان")
    line = models.ForeignKey(Line, on_delete=models.PROTECT, null=True, verbose_name="لاین", related_name='products')
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')

    class Meta:
        verbose_name = 'محصول'
        verbose_name_plural = 'محصولات'
        ordering = ('-created_at', )

    def __str__(self):
        return self.title


class Lead(TimeGeneral):
    STATUS_CHOICES = (
        ('reviewing', 'در حال بررسی'),
        ('converted', 'تبدیل به پروژه'),
        ('cancelled', 'منتفی'),
    )
    
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='crm_leads',
        verbose_name='سازمان',
    )
    customer_name = models.CharField(max_length=100, verbose_name='نام مشتری')
    company_name = models.CharField(max_length=100, verbose_name='نام شرکت', blank=True, null=True)
    phone = models.CharField(max_length=30, verbose_name='شماره تماس', blank=True, null=True)
    email = models.EmailField(max_length=200, verbose_name='ایمیل', blank=True, null=True)
    lines = models.ManyToManyField(Line, verbose_name='لاین‌‌‌ها')
    introduction = models.CharField(max_length=128, verbose_name='نحوه آشنایی', null=True)
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')
    request_date = models.DateField(
        null=True, 
        blank=True, 
        verbose_name='تاریخ ارسال درخواست'
    )
    products = models.ManyToManyField(Product, verbose_name='محصولات')
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='created_leads')
    assigned_to = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='assigned_leads')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='reviewing', verbose_name='وضعیت')
    is_converted_to_project = models.BooleanField(default=False, verbose_name='آیا تبدیل به پروژه شده است؟')

    class Meta:
        verbose_name = 'سرنخ'
        verbose_name_plural = 'سرنخ‌ها'
        ordering = ('-created_at',)

    def __str__(self):
        return f"{self.customer_name}"

    def get_absolute_url(self):
        return reverse('crm:lead-activities', kwargs={'pk': self.pk})

    def get_status_color(self):
        if self.status == 'converted':
            return '#34c759' 
        elif self.status == 'cancelled':
            return '#8e8e93'  
        return '#4c66d6'  
    
    def get_status_color_table_row(self):
        if self.status == 'converted':
            return '#90EE90'  
        elif self.status == 'cancelled':
            return '#e5e5ea' 
        return ''

    def get_product_titles(self):
        the_list = []
        for product in self.products.all():
            the_list.append(product.title)
        return ", ".join(the_list)
    
    def get_line_titles(self):
        the_list = []
        for line in self.lines.all():
            the_list.append(line.title)
        return ", ".join(the_list)
    
    def get_request_date(self):
        if self.request_date:
            return date2jalali(self.request_date).strftime('%Y/%m/%d')
        return '-'


class Activity(TimeGeneral):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, verbose_name='سرنخ', related_name='activities')
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='created_lead_activities')
    assigned_to = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='assigned_lead_activities')
    date = models.DateField(null=True, blank=True, verbose_name='تاریخ')
    description = models.TextField(null=True)

    class Meta:
        verbose_name = 'فرآیند سرنخ'
        verbose_name_plural = 'فرایند سرنخ‌ها'
        ordering = ('-created_at', )

    def get_date(self):
        if self.date:
            return date2jalali(self.date).strftime('%Y/%m/%d')
        return None

class AttachmentFile(TimeGeneral):
    activity = models.ForeignKey(Activity, on_delete=models.SET_NULL, null=True, related_name='files')
    file = models.FileField(upload_to='crm/activities/attachment_files/', verbose_name='فایل')

    class Meta:
        verbose_name = 'فایل'
        verbose_name_plural = 'فایل‌های ضممیه شده'

    def file_name(self):
        return os.path.basename(self.file.name)


class Customer(TimeGeneral):
    full_name = models.CharField(max_length=100, verbose_name='نام')
    phone = models.CharField(max_length=11, verbose_name='موبایل')
    email = models.EmailField(verbose_name='ایمیل')
    province = models.CharField(max_length=30, verbose_name='استان')
    city = models.CharField(max_length=30, verbose_name='شهر')
    joined_at = models.DateField(verbose_name='تاریخ عضویت')
    last_order_date = models.DateField(null=True, blank=True, verbose_name='تاریخ آخرین سفارش')
    orders_count = models.PositiveSmallIntegerField(default=0, verbose_name='تعدد سفارش')
    has_purchase = models.BooleanField(default=False, verbose_name='سابقه خرید')

    class Meta:
        ordering = ('-joined_at', '-id')
        verbose_name = 'مشتری'
        verbose_name_plural = 'مشتریان'

    def __str__(self):
        return f"{self.full_name} - {self.id}"
    

class Order(TimeGeneral):
    id = models.IntegerField(primary_key=True, verbose_name='شناسه')
    order_date = models.DateField()
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20)
    total_amount = models.FloatField()
    tax_amount = models.FloatField()
    discount_amount = models.FloatField()
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')

    class Meta:
        ordering = ('-order_date', '-id')
        verbose_name = 'سفارش'
        verbose_name_plural = 'سفارشات'

    def __str__(self):
        return f"{self.id}"
