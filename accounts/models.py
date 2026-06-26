from django.db import models
from django.utils.safestring import mark_safe
from django.contrib.auth.models import AbstractUser
from django_jalali.db import models as jmodels
from .validators import phone_number_validator, validate_national_id
from django.core.exceptions import ValidationError
from main.models import General, Reward
from .utils import generate_new_verify_code
from django.db.models import Q
import uuid
from jalali_date import datetime2jalali, date2jalali
from django.contrib.auth.hashers import make_password
import hashlib


#----------------------------- Organization ---------------------------------------
class Organization(General):
    title = models.CharField(max_length=255, verbose_name="عنوان سازمان")
    description = models.TextField(verbose_name="توضیحات سازمان(اختیاری)", null=True, blank=True)
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "سازمان"
        verbose_name_plural = "سازمان‌ها"

    def __str__(self):
        return self.title


#----------------------------- Role ---------------------------------------
class Role(General):
    title = models.CharField(max_length=255, verbose_name="عنوان سمت")
    description = models.TextField(verbose_name="توضیحات سمت(اختیاری)", null=True, blank=True)

    class Meta:
        verbose_name = "سمت"
        verbose_name_plural = "سمت‌ها"
        ordering = ('title', )

    def __str__(self):
        return self.title


#----------------------------- User ---------------------------------------
def limit_file_size(value):
    if value.size > 2097152:
        raise ValidationError("حجم عکس بیشتر از 2 مگابایت نمیتواند باشد.")
    if value.height / value.width != 1:
        raise ValidationError("ابعداد عکس باید 1x1 (مربعی) باشد.")


class User(AbstractUser):
    GENDER_CHOICES = [
        ('m', 'آقا'),
        ('f', 'خانم'),
        ('o', 'سایر'),
    ]
    
    first_name = models.CharField(verbose_name="نام", max_length=30, null=True, blank=False)
    last_name = models.CharField(verbose_name="نام خانوادگی", max_length=50, null=True, blank=False)
    date_joined = jmodels.jDateTimeField(verbose_name="تاریخ عضویت", auto_now_add=True, null=True)
    last_update = jmodels.jDateTimeField(verbose_name="آخرین بروزرسانی", auto_now=True, null=True)
    last_login = jmodels.jDateTimeField(verbose_name="آخرین ورود", null=True, blank=True)
    phone = models.CharField(verbose_name="تلفن همراه", null=True, unique=True, max_length=11, validators=[phone_number_validator])
    gender = models.CharField(verbose_name="جنسیت", max_length=1, choices=GENDER_CHOICES, default='m')
    avatar = models.ImageField(verbose_name="عکس پروفایل", null=True, blank=True, \
        upload_to='accounts/avatas/',
        help_text="ابعاد عکس میبایست 1x1 (مربعی) و حجم آن کمتر از 2 مگابایت باشد.")
    
    valid_phone = models.BooleanField(default=False, verbose_name="تایید تلفن همره")
    valid_email = models.BooleanField(default=False, verbose_name="تایید ایمیل")
    email_alerts = models.BooleanField(default=False, verbose_name='ارسال اعلانات با ایمیل')
    
    is_manager = models.BooleanField(verbose_name="مدیر", default=False,\
        help_text="دسترسی کامل دارد.")
    
    is_main_manager = models.BooleanField(verbose_name="مدیرکل", default=False,\
        help_text="تنها یک نفر این سمت را میتواند داشته باشد.")

    is_working = models.BooleanField(default=True)
    work_time = models.PositiveSmallIntegerField(default=8, verbose_name="ساعت کاری در روز")
    priority_cost = models.PositiveIntegerField(default=0, verbose_name="هزینه هر ساعت کاری")
    week_priority_target = models.PositiveIntegerField(default=40, verbose_name='هدف ساعت کاری در هفته') 
    email = models.EmailField(verbose_name="ایمیل", unique=True, null=True)
    org = models.ForeignKey(Organization, null=True, blank=True, verbose_name="سازمان", on_delete=models.SET_NULL)
    role = models.ForeignKey(Role, null=True, blank=True, verbose_name="سمت", on_delete=models.SET_NULL)
    coins = models.IntegerField(verbose_name="تعداد سکه‌ها", null=True, default=150)
    teammate_gifts = models.PositiveIntegerField(verbose_name="تعداد سکه‌های هدیه به همکار", null=True, default=150)
    birth_date = jmodels.jDateField(verbose_name='تاریخ تولد', null=True, blank=True)
    has_updated_version = models.BooleanField(default=False)
    pwa_acknowledged_version = models.CharField(max_length=20, blank=True, default='', 
        verbose_name='نسخهٔ تأییدشدهٔ اپ',
        help_text='با آخرین رکورد ورژن در ادمین هم‌خوان باشد تا اعلان بروزرسانی موبایل نمایش داده نشود.',
    )
    is_super_admin = models.BooleanField(default=False)
    is_crm_admin = models.BooleanField(default=False)
    is_content_creator = models.BooleanField(default=False, verbose_name='امکان تغییر محتوا')
    can_assign_tasks_to_others = models.BooleanField(default=False, verbose_name='امکان اساین کردن تسک خود به دیگران')
    is_finance_manager = models.BooleanField(default=False, verbose_name='مدیر مالی')
    is_reward_payer = models.BooleanField(default=False, verbose_name='پرداخت کننده جوایز', 
                                         help_text='این کاربر مسئول پرداخت جوایز است و در صورت وجود جایزه پرداخت نشده، به او اطلاع داده می‌شود.')
    
    has_access_to_sensitive_data = models.BooleanField(default=False)

    national_id = models.CharField(
        verbose_name="کد ملی",
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        help_text="کد ملی ۱۰ رقمی",
        validators=[validate_national_id],
    )

    REQUIRED_FIELDS = ['email']

    class Meta:
        verbose_name_plural = '   کاربران'
        verbose_name = 'کاربر'

    @property
    def get_month_week_priority_target(self):
        return self.week_priority_target * 4

    def get_date_joined(self):
        return self.date_joined.strftime("%H:%M - %Y/%m/%d")
    get_date_joined.short_description = 'تاریخ عضویت'

    def get_date_joined__date_only(self):
        return self.date_joined.strftime("%Y/%m/%d")

    def get_last_update(self):
        return self.last_update.strftime("%H:%M - %Y/%m/%d")
    get_last_update.short_description = 'آخرین بروزرسانی'

    def get_last_login(self):
        if self.last_login:
            return self.last_login.strftime("%H:%M - %Y/%m/%d")
        return "تاکنون وارد سایت نشده است."
    get_last_login.short_description = 'آخرین ورود'

    def get_gender(self):
        if self.gender == 'm':
            return 'آقای'
        elif self.gender == 'f':
            return 'خانم'
        else:
            return 'سایر'

    def __str__(self):
        if self.get_full_name():
            return self.get_full_name()
        return self.username

    def profile_check(self):
        if self.first_name and self.last_name and self.email and self.gender and self.phone:
            return True
        return False

    @property
    def is_project_manager(self):
        return False

    @property
    def is_verified_customer(self):
        try:
            return self.customer_profile.is_verified
        except CustomerProfile.DoesNotExist:
            return False

    @property
    def is_verified_workshop_owner(self):
        try:
            return self.workshop_owner_profile.is_verified
        except WorkshopOwnerProfile.DoesNotExist:
            return False

    def get_users_of_manager(self):
        return None

    def get_users(self):
        if self.is_manager:
            return User.objects.filter(Q(org=self.org))
        return None

    def get_orgs(self):
        if self.is_main_manager or self.is_manager:
            return Organization.objects.all()
        return Organization.objects.filter(Q(pk=self.org.pk))

    def get_orgs_of_manager(self):
        return None
        
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.__previous_phone = self.phone
            self.__previous_email = self.email

    
    def save(self, *args, **kwargs):   
        if self.__previous_phone != self.phone:
            self.valid_phone = False
        if self.__previous_email != self.email:
            self.valid_email = False
            
        if self.pk is None:
            self.password = make_password(self.password)
        
        super().save(*args, **kwargs)

    def get_session_auth_hash(self):
        """
        Return an HMAC of the password field.
        """
        key_salt = "accounts.User.get_session_auth_hash"
        return hashlib.sha256(
            (key_salt + self.password).encode('utf-8')
        ).hexdigest()


class VerifyCode(General):
    SUBJECT_CHOICES = [
        ("phone", "تلفن همراه"),
        ("email", "ایمیل"),
        ("login", "ورود به سایت"),
        ("customer_login", "ورود/ثبت‌نام مشتری"),
        ("workshop_login", "ورود/ثبت‌نام کسب‌وکار"),
    ]
    STATUS_CHOICES =[
        (0, "نامعتبر"),
        (1, "معتبر"),
        (2, "اعمال شده"),
    ]
    subject = models.CharField(max_length=20, choices=SUBJECT_CHOICES, verbose_name="نوع کد تایید")
    code = models.CharField(max_length=10, blank=True, editable=False, unique=True,
           default=generate_new_verify_code, verbose_name="کد تایید")
    status = models.PositiveSmallIntegerField(default=1, choices=STATUS_CHOICES, verbose_name="وضعیت کد")
    attempts =  models.PositiveSmallIntegerField(default=0, verbose_name="تعداد تلاش")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="کاربر")

    class Meta:
        verbose_name = 'کد تایید'
        verbose_name_plural = 'کدهای تایید'

    def __str__(self):
        return f"{self.subject} - {self.code}"
    
    @property
    def get_status(self):
        return dict(self.STATUS_CHOICES)[self.status]

    @property
    def get_subject(self):
        return dict(self.SUBJECT_CHOICES)[self.subject]


class UserCoinHistory(General):
    TYPE_CHOICES = [
        (1, "افزایش سکه"),
        (0, "کاهش سکه"),
    ]

    SUBJECT_TYPE = [
        ('priority', 'ارزش کار'),
        ('exp_subtask', 'کار معوق'),
        ('gift', 'هدیه'),
        ('bug', 'رفع باگ'),
        ('manual', 'ثبت توسط اپراتور'),
        ('reward', 'درخواست پاداش'),
        ('save_user_mood', 'ثبت حال روز'),
        ('deadline_update', 'تمدید تاریخ ددلاین'),
        ('Lack_planning', 'عدم برنامه ریزی هفتگی'),
        ('admin_coin', 'سکه مدیریت'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="به کاربر", related_name='coins_history')
    from_user = models.ForeignKey(User, null=True, blank=True, \
        on_delete=models.SET_NULL, verbose_name="از طرف کاربر", related_name='gift_coins_history')
    coins = models.PositiveIntegerField(verbose_name="تعداد سکه", default=0)
    message = models.CharField(max_length=50, null=True, blank=True, verbose_name="پیام")
    description = models.CharField(max_length=225, null=True, blank=True, verbose_name="توضیحات")
    type = models.PositiveSmallIntegerField(choices=TYPE_CHOICES, verbose_name="نوع عملیات")
    subject = models.CharField(max_length=20, choices=SUBJECT_TYPE, verbose_name="موضوع عملیات")

    class Meta:
        verbose_name = 'تاریخچه'
        verbose_name_plural = 'تاریخچه سکه‌ها'
        ordering = ('-created_at', )

    def __str__(self):
        return f"{self.user.username} - c{self.coins} - t{self.type}"

    @property
    def is_gift(self):
        if self.subjct == 'gift':
            return True

    def get_type(self):
        return dict(self.TYPE_CHOICES)[self.type]

    def get_subject(self):
        return dict(self.SUBJECT_TYPE)[self.subject]


def generate_new_str_verify_code():
      used_codes = UserRewardHistory.objects.only('code').values_list('code', flat=True)
      code = uuid.uuid4().hex[:5].upper()
      while code in used_codes:
            code = uuid.uuid4().hex[:5].upper()
      return code


class UserRewardHistory(General):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="کاربر", related_name='rewards')
    reward = models.ForeignKey(Reward, on_delete=models.SET_NULL, null=True, verbose_name="پاداش", related_name="users")
    code = models.CharField(default=generate_new_str_verify_code, unique=True, null=True, verbose_name="کد پیگیری", max_length=10)
    is_given = models.BooleanField(default=False, verbose_name="تحویل شده")

    class Meta:
        ordering = ('-created_at', )
        verbose_name = 'تاریخچه'
        verbose_name_plural = 'تاریخچه پاداش‌ها'
    
    def __str__(self):
        return f"{self.user.username } - {self.code}"


class UserMoodHistory(models.Model):
    MOOD_CHOICES = [
        ('5', 'عالی'),
        ('4', 'خوب'),
        ('3', 'عادی'),
        ('2', 'خوب نیستم'),
        ('1', 'اصلا خوب نیستم'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='moods_history', verbose_name="کاربر")
    mood = models.CharField(max_length=10, choices=MOOD_CHOICES, null=True, verbose_name="حال و احوال")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت', null=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش', null=True)
    start_of_day = models.BooleanField(null=True, verbose_name="شروع روز")
    end_of_day = models.BooleanField(null=True, verbose_name="پایان روز")

    class Meta:
        ordering = ('-created_at', )
        verbose_name = 'تاریخچه'
        verbose_name_plural = 'تاریخچه حالِ افراد'
    
    def __str__(self):
        return f"{self.user.username } - {self.mood}"

    def get_mood(self):
        return dict(self.MOOD_CHOICES)[self.mood]

    def get_created_at(self):
        return datetime2jalali(self.created_at).strftime('%H:%M - %Y/%m/%d')
    get_created_at.short_description = 'تاریخ ثبت'

    def get_updated_at(self):
        return datetime2jalali(self.updated_at).strftime('%H:%M - %Y/%m/%d')
    get_updated_at.short_description = 'آخرین ویرایش'


#----------------------------- CustomerProfile ---------------------------------------
class CustomerProfile(models.Model):
    """پروفایل کاربر عادی (مشتری خودرو)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile',
                                verbose_name="کاربر")
    phone = models.CharField(max_length=11, unique=True, verbose_name="تلفن همراه")
    national_id = models.CharField(max_length=10, unique=True, verbose_name="کد ملی",
                                   help_text="کد ملی ۱۰ رقمی",
                                   validators=[validate_national_id])
    is_verified = models.BooleanField(default=False, verbose_name="تأیید شده")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    class Meta:
        verbose_name = "پروفایل مشتری"
        verbose_name_plural = "پروفایل‌های مشتریان"

    def __str__(self):
        return f"{self.user} - {self.phone}"


class CustomerVehicle(models.Model):
    FUEL_PETROL = 'petrol'
    FUEL_DIESEL = 'diesel'
    FUEL_HYBRID = 'hybrid'
    FUEL_CNG = 'cng'
    FUEL_CHOICES = [
        (FUEL_PETROL, 'بنزینی'),
        (FUEL_DIESEL, 'دیزل'),
        (FUEL_HYBRID, 'هیبریدی'),
        (FUEL_CNG, 'دوگانه‌سوز'),
    ]

    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='customer_vehicles', verbose_name='مالک',
    )
    plate = models.CharField(max_length=20, verbose_name='پلاک')
    brand = models.CharField(max_length=60, verbose_name='برند')
    model = models.CharField(max_length=60, verbose_name='مدل')
    year = models.PositiveSmallIntegerField(verbose_name='سال ساخت')
    fuel_type = models.CharField(
        max_length=20, choices=FUEL_CHOICES, default=FUEL_PETROL, verbose_name='نوع سوخت',
    )
    current_km = models.PositiveIntegerField(default=0, verbose_name='کیلومتر فعلی')
    color = models.CharField(max_length=40, blank=True, verbose_name='رنگ')
    notes = models.TextField(blank=True, verbose_name='یادداشت')
    is_primary = models.BooleanField(default=False, verbose_name='خودرو اصلی')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'خودرو مشتری'
        verbose_name_plural = 'خودروهای مشتریان'
        ordering = ('-is_primary', '-created_at')
        constraints = [
            models.UniqueConstraint(fields=['owner', 'plate'], name='customer_vehicle_unique_plate'),
        ]

    def __str__(self):
        return f'{self.plate} — {self.brand} {self.model}'

    def save(self, *args, **kwargs):
        if self.is_primary:
            CustomerVehicle.objects.filter(owner=self.owner, is_primary=True).exclude(pk=self.pk).update(
                is_primary=False,
            )
        super().save(*args, **kwargs)


#----------------------------- WorkshopOwnerProfile ---------------------------------------
class WorkshopOwnerProfile(models.Model):
    """پروفایل صاحب کسب‌وکار (تعویض‌روغنی یا مکانیک)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='workshop_owner_profile',
                                verbose_name="کاربر")
    phone = models.CharField(max_length=11, unique=True, verbose_name="تلفن همراه")
    national_id = models.CharField(max_length=10, unique=True, verbose_name="کد ملی",
                                   help_text="کد ملی ۱۰ رقمی",
                                   validators=[validate_national_id])
    is_verified = models.BooleanField(default=False, verbose_name="تأیید شده")
    is_workshop_owner = models.BooleanField(default=True, verbose_name="صاحب کسب‌وکار")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    class Meta:
        verbose_name = "پروفایل صاحب کسب‌وکار"
        verbose_name_plural = "پروفایل‌های صاحبان کسب‌وکار"

    def __str__(self):
        return f"{self.user} - {self.phone}"
