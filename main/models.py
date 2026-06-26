from email.policy import default
from xml.etree.ElementInclude import default_loader
from django.db import models
from django_jalali.db import models as jmodels
import jdatetime
from datetime import datetime, timezone
from django.utils import timezone
from django.utils.safestring import mark_safe
from ckeditor.fields import RichTextField
from ckeditor_uploader.fields import RichTextUploadingField


def get_weekday_name_jalali(weekday):
    if weekday == 0:
        return 'شنبه'
    elif weekday == 1:
        return 'یک شنبه'
    elif weekday == 2:
        return 'دوشنبه'
    elif weekday == 3:
        return 'سه شنبه'
    elif weekday == 4:
        return 'چهارشنبه'
    elif weekday == 5:
        return 'پنج‌شنبه'
    elif weekday == 6:
        return 'جمعه'
    else:
        return 'unknown weekday'


class General(models.Model):
    created_at = jmodels.jDateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = jmodels.jDateTimeField(auto_now=True, verbose_name='تاریخ ویرایش')
    
    class Meta:
        abstract = True
    
    def get_created_at(self):
        return self.created_at.strftime("%H:%M - %Y/%m/%d")
    get_created_at.short_description = 'تاریخ ایجاد'

    def get_updated_at(self):
        return self.updated_at.strftime("%H:%M - %Y/%m/%d")
    get_updated_at.short_description = 'آخرین بروزرسانی'

    def get_created_at__date(self):
        today = jdatetime.datetime.today().date()
        if self.created_at.date() == today:
            return "امروز"
        return self.created_at.strftime("%Y/%m/%d")
        
    get_created_at.short_description = 'تاریخ ایجاد'

    def get_smart_created_at(self):
        now = timezone.localtime().now().astimezone()
        time = now - self.created_at
        seconds = time.seconds
        minutes = int(seconds / 60)
        hours = int(minutes / 60)
        days = time.days

        if days > 0:
           return self.get_created_at()
        
        elif hours > 0:
            return f"{hours} ساعت پیش"

        elif minutes > 0:
            return f"{minutes} دقیقه پیش"

        else:
            return "به تازگی"
    
    
class SmsLog(General):
    SUBJECT_CHOICES = [
        ('phone_verify', 'تایید موبایل'),
        ('task_expiration', 'کارهای معوق'),
        ('daily_subtask_expiration', 'یادآور کارهای ناتمام روزانه'),
        ('project_invite', 'اضافه شدن به پروژه'),
        ('unreed_comments', 'کامنت‌های نخوانده'),
        ('teammate_gift', 'هدیه سکه به همکار'),
        ('reward', 'ثبت پاداش'),
        ('reward-admin', 'اطلاع ثبت پاداش'),
        ('new_subtask', 'واگذاری کار'),
        ('reject_task', 'عدم تایید کار'),
        ('birth_date', 'تبریک تولد'),
        ('other', 'سایر'),
        ('admin_coin', 'سکه مدیریت'),
        ('meet_alert', 'یادآوری جلسه'),
        ('need_accept_tasks_alert', 'یادآوری تایید کارها'),
        ("user_availability_for_admin", 'تایم خالی کاربر برای هفت روز آینده برای ادمین '), 
        ("user_availability_for_user", 'تایم خالی کاربر برای هفت روز آینده برای خود کاربر '), 
        ("weekly_report", "گزارش هفتگی ساعت کاری انجام شده کاربران"),
        ("unpaid_rewards", "جوایز پرداخت نشده")
    ]

    user = models.ForeignKey('accounts.User', null=True, on_delete=models.SET_NULL, verbose_name='کاربر')
    subject = models.CharField(max_length=30, choices=SUBJECT_CHOICES, default='other', verbose_name='موضوع')
    is_sent = models.BooleanField(default=True, verbose_name='وضعیت ارسال')
    status_code = models.PositiveSmallIntegerField(null=True, verbose_name='کد وضعیت')
    description = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at', )

    
    def status_code_str(self):
        return get_status_code_str(self.status_code)
    status_code_str.short_description = 'پیام وضعیت ارسال'


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super(PublishedManager, self).get_queryset().filter(published=True)

class Reward(General):
    title = models.CharField(max_length=70, null=True, help_text="حداکثر 70 کاراکتر", verbose_name="عنوان")
    max_coins = models.PositiveIntegerField(verbose_name="تعداد سکه")
    stock = models.PositiveSmallIntegerField(default=1, verbose_name="تعداد موجودی")
    image = models.ImageField(upload_to='rewards/', null=True, verbose_name="تصویر")
    published = models.BooleanField(default=True, verbose_name="نمایش در سایت")
    order = models.PositiveSmallIntegerField(default=1, verbose_name="اولویت نمایش", help_text="عدد 1 بالاترین اولویت است")
    
    # Model managers
    objects = models.Manager()  # The default manager.
    published_objects = PublishedManager()  # Our custom manager.

    class Meta:
        ordering = ('order', '-created_at')
        verbose_name = 'پاداش'
        verbose_name_plural = 'لیست پاداش‌ها'
    
    def __str__(self):
        return self.title

    def reduce_stock(self):
        if self.stock > 0:
            self.stock -= 1
            self.save()

    def get_image(self):
        return mark_safe(f"<img load='lazy' src='{self.image.url}' height='100' width='100'>")


class UserLog(General):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    ip = models.CharField(max_length=20)



class SiteSetting(models.Model):
    fav_icon_16 = models.ImageField(null=True, upload_to="site/fav_icons/", help_text="16x16")
    fav_icon_32 = models.ImageField(null=True, upload_to="site/fav_icons/", help_text="32x32")
    fav_icon_180 = models.ImageField(null=True, upload_to="site/fav_icons/", help_text="180x180")

    large_logo_light = models.ImageField(verbose_name="Large Logo (light)", null=True, blank=True, upload_to="site/logo/", help_text="width:150px")
    small_logo_light = models.ImageField(verbose_name="Small Logo (light)", null=True, blank=True, upload_to="site/logo/", help_text="1x1")
    large_logo_dark = models.ImageField(verbose_name="Large Logo (dark)", null=True, blank=True, upload_to="site/logo/", help_text="width:150px")
    small_logo_dark = models.ImageField(verbose_name="Small Logo (dark)", null=True, blank=True, upload_to="site/logo/", help_text="1x1")
    title = models.CharField(null=True, default="site name", max_length=50)
    date_created = jmodels.jDateTimeField(null=True, auto_now_add=True)
    last_updated = jmodels.jDateTimeField(null=True, auto_now=True)

    login_background = models.ImageField(null=True, blank=True, upload_to="site/backgrounds/")
    login_title = models.CharField(null=True, blank=True, default="", max_length=50)
    login_description = models.TextField(null=True, blank=True, default="")

    admin_message = models.TextField(null=True, blank=True)

    def __str__(self) -> str:
        return "تنظیمات پیش فرض"

    class Meta:
        verbose_name = 'تظیمات سایت'
        verbose_name_plural = 'تظیمات سایت'


# Application Version Control 
class Version(General):
    number = models.CharField(max_length=10, help_text='نمونه‌ی صحیح: 1.0.0', verbose_name="عدد ورژن")
    description = RichTextField(null=True, verbose_name="توضیحات ورژن")
    done_at = jmodels.jDateField()
    install_package = models.FileField(
        upload_to='pwa/releases/',
        null=True,
        blank=True,
        verbose_name='فایل نصب',
        help_text='اختیاری: APK یا بستهٔ نصب برای لینک دانلود در اعلان موبایل',
    )

    class Meta:
        ordering = ('-done_at', '-id')

    def get_done_at(self):
        weekday_name = get_weekday_name_jalali(self.done_at.weekday())
        date =  self.done_at.strftime("%Y/%m/%d")
        return f"{weekday_name}, {date}"


def get_status_code_str(status_code):
    if status_code == 200:
        return "درخواست تایید شد"
    elif status_code == 400:
        return "پارامترها ناقص هستند"
    elif status_code == 401:
        return "حساب کاربری غیرفعال شده است"
    elif status_code == 402:
        return "عملیات ناموفق بود"
    elif status_code == 403:
        return " کد شناسائی API-Key معتبر نمی‌باشد"
    elif status_code == 404:
        return "متد نامشخص است"
    elif status_code == 405:
        return "متد Get/Post اشتباه است"
    elif status_code == 406:
        return "پارامترهای اجباری خالی ارسال شده اند"
    elif status_code == 407:
        return "دسترسی به اطلاعات مورد نظر برای شما امکان پذیر نیست"
    elif status_code == 409:
        return "سرور قادر به پاسخگوئی نیست بعدا تلاش کنید"
    elif status_code == 411:
        return "دریافت کننده نامعتبر است"
    elif status_code == 412:
        return "ارسال کننده نامعتبر است"
    elif status_code == 413:
        return "پیام خالی است و یا طول پیام بیش از حد مجاز می‌باشد. حداکثر طول کل متن پیامک 900 کاراکتر می باشد"
    elif status_code == 414:
        return "حجم درخواست بیشتر از حد مجاز است ،ارسال پیامک :هر فراخوانی حداکثر 200 رکوردو کنترل وضعیت :هر فراخوانی 500 رکورد"
    elif status_code == 415:
        return "اندیس شروع بزرگ تر از کل تعداد شماره های مورد نظر است"
    elif status_code == 416:
        return "IP سرویس مبدا با تنظیمات مطابقت ندارد"
    elif status_code == 417:
        return "تاریخ ارسال اشتباه است و فرمت آن صحیح نمی باشد."
    elif status_code == 418:
        return "اعتبار شما کافی نمی‌باشد"
    elif status_code == 419:
        return "طول آرایه متن و گیرنده و فرستنده هم اندازه نیست"
    elif status_code == 420:
        return "استفاده از لینک در متن پیام برای شما محدود شده است"
    elif status_code == 422:
        return "داده ها به دلیل وجود کاراکتر نامناسب قابل پردازش نیست"
    elif status_code == 424:
        return "الگوی مورد نظر پیدا نشد"
    elif status_code == 426:
        return "استفاده از این متد نیازمند سرویس پیشرفته می‌باشد"
    elif status_code == 427:
        return "استفاده از این خط نیازمند ایجاد سطح دسترسی می باشد"
    elif status_code == 428:
        return "ارسال کد از طریق تماس تلفنی امکان پذیر نیست"
    elif status_code == 429:
        return "IP محدود شده است"
    elif status_code == 431:
        return "ساختار کد صحیح نمی‌باشد"
    elif status_code == 432:
        return "پارامتر کد در متن پیام پیدا نشد"
    elif status_code == 451:
        return "فراخوانی بیش از حد در بازه زمانی مشخص IP محدود شده"
    elif status_code == 501:
        return "فقط امکان ارسال پیام تست به شماره صاحب حساب کاربری وجود دارد"
    elif status_code == 500:
        return "خطای سمت سرور"
    elif status_code == 999:
        return "خطای بک اند"
    else:
        return "خطای ناشناخته"