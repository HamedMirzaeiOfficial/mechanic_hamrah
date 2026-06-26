from django.core.mail import EmailMessage
from django.template.loader import get_template
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.urls import reverse
from accounts.models import UserCoinHistory
from main.utils import send_sms
from sdo.models import Project
from simple_history.models import HistoricalRecords
from colorfield.fields import ColorField
from jalali_date import datetime2jalali, date2jalali
from . utils import get_shamsi_date, get_day_name
from datetime import *
from sdo.validators import limit_file_size



class TimeGeneral(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ آخرین بروزرسانی')

    def get_created_at(self):
        return datetime2jalali(self.created_at).strftime('%H:%M - %Y/%m/%d')
    get_created_at.short_description = 'تاریخ ایجاد'

    def get_updated_at(self):
        return datetime2jalali(self.updated_at).strftime('%H:%M - %Y/%m/%d')
    get_updated_at.short_description = 'آخرین بروزرسانی'

    @property
    def get_shamsi_created_at(self):
        return get_shamsi_date(self.created_at)

    class Meta:
        abstract = True


class TaskSettings(TimeGeneral):
    minus_coins_for_past_date_tasks = models.IntegerField(verbose_name='تعداد سکه منفی برای تسک های عقب افتاده', default=30)

    class Meta:
        verbose_name = 'تنظیمات تسک ها'
        verbose_name_plural = 'تنظیمات تسک ها'


class Costumer(TimeGeneral):
    is_active = models.BooleanField(default=True)
    title = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.title


class WorkDay(TimeGeneral):
    date = models.DateField()
    work_time = models.PositiveSmallIntegerField(default=8)
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)

    def __str__(self) -> str:
        return self.get_date + ' - ' + self.user.get_full_name()  + ' - ' + str(self.work_time)

    class Meta:
        ordering = ('date', )

    @property
    def get_date(self):
        return date2jalali(self.date).strftime('%Y/%m/%d')
    
    @property
    def get_full_date(self):
        return get_day_name(self.date) + " " + self.get_date


class Label(TimeGeneral):
    org = models.ForeignKey('accounts.Organization', on_delete=models.CASCADE, null=True)
    title = models.CharField(max_length=128, unique=True)
    bg_color = ColorField()
    text_color = ColorField(default="#FFFFFF")
    is_tech = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.title

    class Meta:
        ordering = ('title',)


class WorkTask(TimeGeneral):
    STATUS_CHOICES = [
        ('done', 'انجام شده'),
        ('added', 'ثبت اولیه'),
        ('todo', 'در صف انجام'),
        ('past_date', 'عقب افتاده'),
        ('doing', 'در حال انجام'),
        ('canceled', 'لغو شده'),
        ('deleted', 'حذف شده'),
        ('check_need', 'نیاز به بررسی'),
    ]

    PM_STATUS_CHOICES = [
        ('approved', 'تایید'),
        ('rejected', 'عدم تایید'),
        ('open', 'باز'),
        ('pending', 'در حال بررسی'),
    ]

    ADMIN_STATUS_CHOICES = [
        ('approved', 'تایید'),
        ('rejected', 'عدم تایید'),
        ('open', 'باز'),
        ('pending', 'در حال بررسی'),
    ]

    AUTO_TYPE_CHOICES = [
        ('periodic_task', 'تسک دوره‌ای'),
    ]

    REPEAT_TYPE_CHOICES = [
        ('daily', 'روزانه'),
        ('weekly', 'هفتگی'),
        ('monthly', 'ماهانه'),
    ]

    history = HistoricalRecords()
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.CASCADE, related_name='work_tasks', verbose_name='پروژه')
    title = models.CharField(max_length=225, verbose_name='عنوان کار')
    base_deadline = models.DateField(verbose_name='تاریخ ددلاین (ثبت اول)', null=True, blank=True)
    deadline = models.DateField(verbose_name='تاریخ ددلاین', null=True, blank=True)
    deadline_time = models.TimeField(null=True, blank=True, verbose_name='ساعت ددلاین')
    deadline_edits = models.PositiveSmallIntegerField(default=0, verbose_name='تعداد ویرایش ددلاین')
    done_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ انجام')
    created_by = models.ForeignKey('accounts.User', related_name='created_work_tasks', \
                                   null=True, blank=True, on_delete=models.PROTECT, \
                                    verbose_name='ایجاد توسط')
    
    assigned_to = models.ForeignKey('accounts.User',related_name='assigned_work_tasks', \
                                    null=True, blank=True, 
                                    on_delete=models.PROTECT, verbose_name='واگذاری')
    
    project_manager = models.ForeignKey('accounts.User',related_name='project_work_tasks',
                                        null=True, blank=True,
                                        on_delete=models.PROTECT, verbose_name='مدیر پروژه')
    
    awaiting_approval_user = models.ForeignKey('accounts.User',related_name='awaiting_approval_user_work_tasks',
                                        null=True, blank=True,
                                        on_delete=models.PROTECT, verbose_name='در انتظار تایید کاربر')
    
    description = models.TextField(null=True, blank=False, verbose_name='توضیحات')
    labels = models.ManyToManyField(Label, blank=True, verbose_name='برچسب‌ها')
    status = models.CharField(max_length=20, default='added', choices=STATUS_CHOICES, verbose_name='وضعیت کار')
    
    pm_status = models.CharField(max_length=20, default='open', choices=PM_STATUS_CHOICES, verbose_name='وضعیت مدیر پروژه')
    
    admin_status = models.CharField(max_length=20, default='open', choices=ADMIN_STATUS_CHOICES, verbose_name='وضعیت مدیریت کل')
    
    ordering = models.PositiveSmallIntegerField(default=1, verbose_name='اولویت')
    is_auto = models.BooleanField(default=False)
    auto_type = models.CharField(max_length=30, null=True, blank=True, choices=AUTO_TYPE_CHOICES, verbose_name='نوع ساخت خودکار')

    interval_period = models.PositiveSmallIntegerField(default=0, verbose_name='تکرار دوره‌ای (روز)')
    cost = models.PositiveIntegerField(default=0, verbose_name='هزینه ساعت کاری')
    base_priority = models.FloatField(verbose_name='ارزش کار (ثبت اول)', null=True, blank=True)
    priority = models.FloatField(default=0, verbose_name='ارزش کار')
    pm_status_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ ثبت وضعیت مدیر پروژه')
    admin_status_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ ثبت وضعیت مدیریت کل')

    positive_coins = models.PositiveSmallIntegerField(default=0, verbose_name='سکه مثبت')
    negative_coins = models.PositiveSmallIntegerField(default=0, verbose_name='سکه منفی')
    positive_coins_added = models.BooleanField(default=False, verbose_name='سکه مثبت اضافه شده؟')
    negative_coins_added = models.BooleanField(default=False, verbose_name='سکه منفی اضافه شده؟')
    
    is_done = models.BooleanField(default=False, verbose_name='انجام شده (نهایی)')
    alert_sent = models.BooleanField(default=False)
    admin_description = models.TextField(verbose_name='توضیحات ادمین', blank=True, null=True)

    
    repeat_type = models.CharField(max_length=10, choices=REPEAT_TYPE_CHOICES, verbose_name='نوع تکرار', null=True, blank=True)
    repeat_until = models.DateField(null=True, blank=True, verbose_name='تاریخ پایان تکرار')
    repeat_days_of_week = models.TextField(null=True, blank=True, verbose_name='روزهای هفته تکرار') 


    def __str__(self) -> str:
        return self.title + "-" + str(self.id)
    
    class Meta:
        ordering = ('deadline', )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pre_deadline = self.deadline
        self.__status = self.status
        self.__positive_coins_added = self.positive_coins_added
        self.__pm_status = self.pm_status
        self.__is_done = self.is_done
        self.__pre_assigned_to = self.assigned_to

    def get_absolute_url(self):
        return 'https://sdo.ir' + reverse("work:tasks") + '?search=id-' + str(self.pk)

    def save(self, *args, **kwargs):
        now = datetime.now()
        today = now.date()

        if not self.base_priority:
            self.base_priority = self.priority

        if self.__pm_status != self.pm_status:
            self.pm_status_updated_at = now

        if self.deadline and not self.base_deadline:
            self.base_deadline = self.deadline
        if self.deadline and self.__pre_deadline:
            if self.deadline > self.__pre_deadline:
                self.deadline_edits += 1
        
        if self.__status != self.status:
            if self.status == 'done':
                self.done_at = now
        
        if self.status == 'added':
            self.awaiting_approval_user = None
            self.pm_status = 'open'

        if not self.project_manager and self.project:
            self.project_manager = self.project.created_by

        if self.project_manager and self.status in ['done'] and self.deadline:
            if self.project_manager != self.assigned_to:
                if self.pm_status == 'open':
                    self.awaiting_approval_user = self.project_manager
                elif self.pm_status != 'pending':
                    self.awaiting_approval_user = None
        
        if self.pm_status == 'open' and self.status == 'done' and self.deadline:
            if self.assigned_to == self.project_manager:
                self.pm_status = 'approved'
        
        if self.pm_status == 'approved':
            self.is_done = True
        else:
            self.is_done = False

        if self.pm_status in ['approved', 'rejected']:
            self.awaiting_approval_user = None


        if self.deadline and self.assigned_to and self.priority != None:
            date = today
            if self.created_at:
                date = self.created_at.date()
            if self.assigned_to != self.created_by:
                coins = 3 * self.priority
            elif self.deadline > date:
                coins = 2 * self.priority
            else:
                coins = 0

            if coins == int(coins):
                coins = int(coins)
            self.positive_coins = coins
            
        if self.admin_status == 'approved':
            if not self.positive_coins_added:
                if self.assigned_to and self.deadline:
                    coins = self.positive_coins
                    if coins:
                        UserCoinHistory.objects.create(type=1, subject='priority', user=self.assigned_to,coins=coins, description=f'{coins} سکه بابت انجام کار {self.id}#')
                        self.positive_coins_added = True
        
        if self.status == 'deleted' or self.pm_status == 'rejected':
            self.is_done = False
        
        if self.status == 'deleted' and self.awaiting_approval_user:
            self.awaiting_approval_user = None

        super().save(*args, **kwargs)

        
    @property
    def get_priority(self):
        value = self.priority
        if int(value) == value:
            return int(value)
        return value
    
    @property
    def get_status(self):
        return dict(self.STATUS_CHOICES)[self.status]
    
    @property
    def get_pm_status(self):
        return dict(self.PM_STATUS_CHOICES)[self.pm_status]
    
    @property
    def get_admin_status(self):
        return dict(self.ADMIN_STATUS_CHOICES)[self.admin_status]
    
    @property
    def get_status_color(self):
        if self.status == 'done':
            return 'success'
        if self.status in ['past_date', 'check_need']:
            return 'danger'
        return 'light'
    
    @property
    def get_pm_status_color(self):
        if self.pm_status == 'approved':
            return 'success'
        if self.pm_status == 'rejected':
            return 'danger'
        if self.pm_status == 'pending':
            return 'primary'
        return 'light'
    
    @property
    def get_admin_status_color(self):
        if self.admin_status == 'approved':
            return 'success'
        if self.admin_status == 'rejected':
            return 'danger'
        if self.admin_status == 'pending':
            return 'primary'
        return 'light'
    
    @property
    def get_deadline_shamsi_date(self):
        if self.deadline:
            return get_shamsi_date(self.deadline)
        return ''
    
    @property
    def get_base_deadline(self):
        if self.base_deadline:
            return date2jalali(self.base_deadline).strftime('%Y/%m/%d')
        return '-'
    
    @property
    def get_deadline(self):
        if self.deadline:
            return date2jalali(self.deadline).strftime('%Y/%m/%d')
        return '-'
    
    @property
    def get_done_at(self):
        if self.done_at:
            return datetime2jalali(self.done_at).strftime('%H:%M - %Y/%m/%d')
        return '-'
    
    @property
    def get_pm_status_updated_at(self):
        if self.pm_status_updated_at:
            return datetime2jalali(self.pm_status_updated_at).strftime('%H:%M - %Y/%m/%d')
        return '-'


class Comment(TimeGeneral):
    task = models.ForeignKey(WorkTask, on_delete=models.CASCADE, verbose_name='کار')
    created_by = models.ForeignKey('accounts.User', on_delete=models.PROTECT, verbose_name='ایجاد توسط')
    content = models.TextField(verbose_name='محتوا')


class WorkTaskAttachment(TimeGeneral):
    """
    Attach files/images to a WorkTask.
    Used by the realtime (paste/select) attachment UI in modals.
    """
    task = models.ForeignKey(WorkTask, on_delete=models.CASCADE, related_name='attachments', verbose_name='کار')
    file = models.FileField(
        upload_to='work/atachments/',
        verbose_name='فایل',
        validators=[limit_file_size],
    )
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='کاربر', related_name='task_attachments')

    class Meta:
        verbose_name = 'فایل تسک'
        verbose_name_plural = 'فایل‌های تسک'
        ordering = ('-created_at',)

    def __str__(self):
        return str(self.file)

    def get_filename(self):
        # Keep consistent with other apps
        import os
        return os.path.basename(self.file.name)

    def delete(self, using=None, keep_parents=False):
        """
        Remove the underlying file from storage (local/S3/etc.).
        Django does not delete FileField files automatically when the row is removed.
        """
        if self.file and self.file.name:
            self.file.delete(save=False)
        super().delete(using=using, keep_parents=keep_parents)


class History(TimeGeneral):
    TYPE_CHOICES = [
        ('add', 'افزودن'),
        ('edit', 'ویرایش'),
        ('delete', 'حذف'),
    ]
    task = models.ForeignKey(WorkTask, on_delete=models.CASCADE, verbose_name='کار')
    user = models.ForeignKey('accounts.User', on_delete=models.PROTECT, verbose_name='کاربر')
    field_en = models.CharField(max_length=30, verbose_name='نام فیلد در دیتابیس')
    field_fa = models.CharField(max_length=30, verbose_name='نام فیلد')
    old_value = models.TextField(verbose_name='مقدار قبلی')
    new_value = models.TextField(verbose_name='مقدار جدید')
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, verbose_name='نوع عملیات')


@receiver(pre_delete, sender=WorkTask)
def _delete_work_task_attachment_files_from_storage(sender, instance, **kwargs):
    """
    When a WorkTask is deleted, related rows may be removed via CASCADE without calling
    WorkTaskAttachment.delete(), so storage must be cleared explicitly.
    """
    for attachment in instance.attachments.all():
        if attachment.file and attachment.file.name:
            attachment.file.delete(save=False)