from datetime import date, datetime, timedelta
import os
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from jalali_date import datetime2jalali, date2jalali
from django.utils.text import slugify
from django_jalali.db import models as jmodels
from django.urls import reverse
from simple_history.models import HistoricalRecords
from sdo.validators import limit_file_size



class TimeGeneral(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ ویرایش')
    
    class Meta:
        abstract = True
    
    def get_created_at(self):
        return datetime2jalali(self.created_at).strftime("%H:%M - %Y/%m/%d")
    get_created_at.short_description = 'تاریخ ایجاد'

    def get_created_at_date(self):
        return datetime2jalali(self.created_at).strftime("%Y/%m/%d")

    def get_updated_at(self):
        return datetime2jalali(self.updated_at).strftime("%H:%M - %Y/%m/%d")
    get_updated_at.short_description = 'آخرین بروزرسانی'


class CostCenter(TimeGeneral):
    title = models.CharField(max_length=125, null=True, verbose_name='عنوان')

    class Meta:
        verbose_name = 'مرکز هزینه'
        verbose_name_plural = 'لیست مرکز هزینه‌ها'
        ordering = ('-created_at', )

    def __str__(self) -> str:
        return self.title


class Wallet(TimeGeneral):
    user = models.OneToOneField('accounts.User', on_delete=models.PROTECT, \
                                verbose_name='کاربر', related_name='wallet')
    slug = models.SlugField(unique=True, verbose_name='شناسه', null=True, blank=True)
    balance = models.IntegerField(default=0, verbose_name='موجودی')
    is_active = models.BooleanField(default=True, verbose_name='کیف پول فعال است.', \
                    help_text='درصورتیکه غیرفعال شود، کاربر امکان استفاده از آن را ندارد.')
    
    class Meta:
        verbose_name = 'کیف پول'
        verbose_name_plural = 'لیست کیف پول‌ها'
        ordering = ('-created_at', )

    def __str__(self) -> str:
        return self.user.get_full_name()
    
    def get_is_active(self):
        return 'فعال' if self.is_active else 'غیرفعال'
    
    def show_is_active(self):
        return 1 if self.is_active else 0
    
    def get_status_color(self):
        if self.is_active:
            return 'success'
        else:
            return 'warning'
    

    def save(self, *args, **kwargs):
        # Auto-generate slug when saving the object
        if not self.slug:
            self.slug = slugify(self.user.username)
        super().save(*args, **kwargs)


class Transaction(TimeGeneral):
    TYPE_CHOICES = [
        ('deposit', 'واریز'),
        ('withdraw', 'برداشت')
    ]

    STATUS_CHOICES = [
        ('added', 'ثبت اولیه'),
        ('approved', 'تایید شده'),
        ('rejected', 'عدم تایید'),
    ]
    title = models.CharField(max_length=125, verbose_name='شرح تراکنش')
    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, \
                               related_name='transactions', verbose_name='کیف پول')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, null=True, verbose_name='نوع تراکنش')
    amount = models.PositiveIntegerField(null=True, verbose_name='مبلغ (تومان)')
    factor = models.FileField(null=True, blank=True, verbose_name='فاکتور', \
                              upload_to='finance/transactions/')
    cost_center = models.ForeignKey(CostCenter, on_delete=models.PROTECT, \
                                    related_name='transactions', verbose_name='مرکز هزینه')
    project = models.ForeignKey('sdo.Project', on_delete=models.PROTECT, related_name='transactions',\
                                verbose_name='پروژه')
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')
    admin_comment = models.TextField(null=True, blank=True, verbose_name='پیام مدیریت')
    date = jmodels.jDateField(verbose_name='تاریخ تراکنش')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='added', verbose_name='تایید شده')

    class Meta:
        verbose_name = 'تراکنش'
        verbose_name_plural = 'لیست تراکنش‌ها'
        ordering = ('-date', )
    
    def __str__(self) -> str:
        return self.title
    
    def get_type(self):
        return dict(self.TYPE_CHOICES)[self.type]
    
    def get_status(self):
        print(self.status)

        return dict(self.STATUS_CHOICES)[self.status]
    
    def get_status_color(self):
        if self.status == 'added':
            return 'info'
        elif self.status == 'approved':
            return 'success'
        elif self.status == 'rejected':
            return 'danger'
       
    
    
    def get_date(self):
        if self.date:
            return date2jalali(self.date).strftime("%Y/%m/%d")
        return None


class FinancialTag(TimeGeneral):
    """Financial tags for categorizing financial entries"""
    org = models.ForeignKey('accounts.Organization', on_delete=models.CASCADE, null=True, verbose_name='سازمان')
    title = models.CharField(max_length=128, verbose_name='عنوان تگ')
    bg_color = models.CharField(max_length=7, default='#007bff', verbose_name='رنگ پس‌زمینه')
    text_color = models.CharField(max_length=7, default='#FFFFFF', verbose_name='رنگ متن')
    
    class Meta:
        verbose_name = 'تگ مالی'
        verbose_name_plural = 'تگ‌های مالی'
        ordering = ('title',)
        unique_together = ('org', 'title')
    
    def __str__(self):
        return self.title


class FinancialAccount(TimeGeneral):
    ACCOUNT_TYPE_CHOICES = [
        ('company_bank', 'حساب بانکی شرکت'),
        ('petty_cash', 'تنخواه گردان'),
    ]
    org = models.ForeignKey('accounts.Organization', on_delete=models.CASCADE, null=True, verbose_name='سازمان')
    title = models.CharField(max_length=255, verbose_name='عنوان حساب')
    account_type = models.CharField(
        max_length=20, choices=ACCOUNT_TYPE_CHOICES, default='company_bank', verbose_name='نوع حساب'
    )
    account_number = models.CharField(max_length=100, blank=True, null=True, verbose_name='شماره حساب')
    holder_user = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='financial_accounts_held', verbose_name='تنخواه‌گردان / صاحب حساب'
    )
    description = models.TextField(blank=True, null=True, verbose_name='توضیحات')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'حساب بانکی / تنخواه گردان'
        verbose_name_plural = 'حساب‌ها و تنخواه گردان‌ها'
        ordering = ('account_type', 'title')

    def __str__(self):
        if self.holder_user:
            return f"{self.title} ({self.get_account_type_display()}) — {self.holder_user.get_full_name() or self.holder_user.username}"
        return f"{self.title} ({self.get_account_type_display()})"

    def save(self, *args, **kwargs):
        if not self.org_id and self.holder_user_id and getattr(self.holder_user, 'org_id', None):
            self.org = self.holder_user.org
        super().save(*args, **kwargs)


class FinancialEntry(TimeGeneral):
    """Financial entries (income and expense)"""
    ENTRY_TYPE_CHOICES = [
        ('income', 'درآمد'),
        ('expense', 'هزینه'),
        ('transfer', 'انتقال'),
    ]
    
    OFFICIAL_TYPE_CHOICES = [
        ('official', 'رسمی'),
        ('unofficial', 'غیر رسمی'),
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
    
    history = HistoricalRecords()
    
    project = models.ForeignKey('sdo.Project', on_delete=models.CASCADE, related_name='financial_entries', verbose_name='پروژه')
    title = models.CharField(max_length=225, verbose_name='عنوان')
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPE_CHOICES, verbose_name='نوع ورودی')
    official_type = models.CharField(max_length=20, choices=OFFICIAL_TYPE_CHOICES, default='official', verbose_name='نوع درآمد/هزینه')
    invoice_number = models.CharField(max_length=100, blank=True, null=True, verbose_name='شماره فاکتور')
    amount = models.BigIntegerField(verbose_name='مبلغ (ریال)', help_text='مبلغ به ریال')
    date = jmodels.jDateField(verbose_name='تاریخ')
    description = models.TextField(blank=True, null=True, verbose_name='توضیحات')
    
    created_by = models.ForeignKey('accounts.User', related_name='created_financial_entries', 
                                   on_delete=models.PROTECT, verbose_name='ایجاد توسط')
    project_manager = models.ForeignKey('accounts.User', related_name='pm_financial_entries',
                                        null=True, blank=True, on_delete=models.PROTECT, 
                                        verbose_name='مدیر پروژه')
    awaiting_approval_user = models.ForeignKey('accounts.User', related_name='awaiting_approval_financial_entries',
                                               null=True, blank=True, on_delete=models.PROTECT,
                                               verbose_name='در انتظار تایید کاربر')
    
    pm_status = models.CharField(max_length=20, choices=PM_STATUS_CHOICES, default='open', 
                                 verbose_name='وضعیت مدیر پروژه')
    admin_status = models.CharField(max_length=20, choices=ADMIN_STATUS_CHOICES, default='open',
                                    verbose_name='وضعیت مدیر کل')
    
    admin_description = models.TextField(verbose_name='توضیحات ادمین', blank=True, null=True)
    pm_status_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ ثبت وضعیت مدیر پروژه')
    admin_status_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ ثبت وضعیت مدیریت کل')
    
    labels = models.ManyToManyField(FinancialTag, blank=True, verbose_name='تگ‌ها')
    # For entry_type='transfer', this field represents "from account" (از حساب).
    account = models.ForeignKey(
        FinancialAccount,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='financial_entries',
        verbose_name='از حساب',
    )
    # Only used for entry_type='transfer' (انتقال): destination account (به حساب).
    to_account = models.ForeignKey(
        FinancialAccount,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='financial_transfer_to_entries',
        verbose_name='به حساب',
    )

    class Meta:
        verbose_name = 'ورودی مالی'
        verbose_name_plural = 'ورودی‌های مالی'
        ordering = ('-date', '-created_at')
    
    def __str__(self):
        return f"{self.title} - {self.get_entry_type_display()} - {self.amount:,} ریال"
    
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('finance:financial-entry-detail', kwargs={'pk': self.pk})
    
    def get_date_shamsi(self):
        if self.date:
            # jDateField returns jdatetime.date object when accessed
            # Check if it's already a jdatetime.date (has togregorian method)
            if hasattr(self.date, 'togregorian'):
                # It's already a jdatetime.date, format directly
                return self.date.strftime("%Y/%m/%d")
            else:
                # It's a gregorian date, convert to jalali
                return date2jalali(self.date).strftime("%Y/%m/%d")
        return None
    
    def get_amount_formatted(self):
        """Format amount with thousand separators"""
        return f"{self.amount:,}"
    
    def get_signed_amount(self):
        """Get amount with sign (positive for income, negative for expense)"""
        if self.entry_type == 'income':
            return self.amount
        if self.entry_type == 'expense':
            return -self.amount
        # transfer entries don't affect project net profit/loss directly
        return 0
    
    def is_approved(self):
        """Check if entry is approved"""
        return self.pm_status == 'approved' and self.admin_status == 'approved'
    
    def get_status_color(self):
        """Get status color for display"""
        if self.pm_status == 'rejected' or self.admin_status == 'rejected':
            return 'danger'
        elif self.is_approved():
            return 'success'
        elif self.pm_status == 'approved' and self.admin_status == 'open':
            return 'warning'
        else:
            return 'info'


class FinancialEntryAttachment(TimeGeneral):
    """Attach files/images to a FinancialEntry (same UX pattern as WorkTask attachments)."""

    entry = models.ForeignKey(
        FinancialEntry,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='ورودی مالی',
    )
    file = models.FileField(
        upload_to='finance/attachments/',
        verbose_name='فایل',
        validators=[limit_file_size],
    )
    description = models.TextField(null=True, blank=True, verbose_name='توضیحات')
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='کاربر',
        related_name='financial_entry_attachments',
    )

    class Meta:
        verbose_name = 'پیوست ورودی مالی'
        verbose_name_plural = 'پیوست‌های ورودی مالی'
        ordering = ('-created_at',)

    def __str__(self):
        return str(self.file)

    def get_filename(self):
        return os.path.basename(self.file.name)

    def delete(self, using=None, keep_parents=False):
        if self.file and self.file.name:
            self.file.delete(save=False)
        super().delete(using=using, keep_parents=keep_parents)


@receiver(pre_delete, sender=FinancialEntry)
def _delete_financial_entry_attachment_files_from_storage(sender, instance, **kwargs):
    """CASCADE may skip FileField cleanup; clear storage when the entry is deleted."""
    for attachment in instance.attachments.all():
        if attachment.file and attachment.file.name:
            attachment.file.delete(save=False)


class ProjectFinancialStatus(TimeGeneral):
    """Project financial status (calculated periodically)"""
    project = models.OneToOneField('sdo.Project', on_delete=models.CASCADE, 
                                   related_name='financial_status', verbose_name='پروژه')
    total_income = models.BigIntegerField(default=0, verbose_name='مجموع درآمد (ریال)')
    total_expense = models.BigIntegerField(default=0, verbose_name='مجموع هزینه (ریال)')
    total_salary_cost = models.BigIntegerField(default=0, verbose_name='مجموع هزینه حقوق (ریال)')
    net = models.BigIntegerField(default=0, verbose_name='خالص (ریال)')
    is_negative = models.BooleanField(default=False, verbose_name='در ضرر')
    calculated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ آخرین محاسبه')
    
    class Meta:
        verbose_name = 'وضعیت مالی پروژه'
        verbose_name_plural = 'وضعیت‌های مالی پروژه‌ها'
        ordering = ('-calculated_at',)
    
    def __str__(self):
        status = 'ضرر' if self.is_negative else 'سود'
        return f"{self.project.title} - {status} - {self.net:,} ریال"
    
    def get_net_formatted(self):
        """Format net amount with thousand separators"""
        return f"{self.net:,}"
    
    def get_calculated_at_shamsi(self):
        """Get calculation date formatted"""
        return datetime2jalali(self.calculated_at).strftime("%H:%M - %Y/%m/%d")


class UserSalaryHistory(TimeGeneral):
    """User salary history"""
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='salary_history', verbose_name='کاربر')
    salary = models.PositiveIntegerField(verbose_name='حقوق (ریال)', help_text='حقوق به ریال')
    monthly_insurance = models.PositiveIntegerField(default=0, verbose_name='مبلغ بیمه ماهانه (ریال)', help_text='مبلغ بیمه ماهانه به ریال')
    date_from = models.DateField(verbose_name='از تاریخ')
    date_to = models.DateField(verbose_name='تا تاریخ', null=True, blank=True, help_text='خالی بگذارید برای حقوق فعلی')
    description = models.TextField(blank=True, null=True, verbose_name='توضیحات')
    
    class Meta:
        verbose_name = 'تاریخچه حقوق'
        verbose_name_plural = 'تاریخچه حقوق کاربران'
        ordering = ('-date_from', '-created_at')
        indexes = [
            models.Index(fields=['user', '-date_from']),
        ]
    
    def __str__(self):
        date_to_str = self.get_date_to_shamsi() if self.date_to else 'فعلی'
        total_compensation = self.salary + (self.monthly_insurance or 0)
        return f"{self.user.get_full_name() or self.user.username} - {self.get_date_from_shamsi()} تا {date_to_str} - {total_compensation:,} ریال (حقوق+بیمه)"
    
    def get_date_from_shamsi(self):
        """Get start date formatted"""
        if not self.date_from:
            return None
        return date2jalali(self.date_from).strftime("%Y/%m/%d")
    
    def get_date_to_shamsi(self):
        """Get end date formatted"""
        if not self.date_to:
            return None
        return date2jalali(self.date_to).strftime("%Y/%m/%d")
    
    def get_salary_formatted(self):
        """Format salary with thousand separators"""
        return f"{self.salary:,}"

    def get_monthly_insurance_formatted(self):
        """Format monthly insurance with thousand separators"""
        return f"{(self.monthly_insurance or 0):,}"

    def get_total_monthly_compensation(self):
        """Get total monthly compensation (salary + monthly insurance)"""
        return self.salary + (self.monthly_insurance or 0)

    def get_total_monthly_compensation_formatted(self):
        """Format total monthly compensation with thousand separators"""
        return f"{self.get_total_monthly_compensation():,}"
    
    @staticmethod
    def get_user_salary_at_date(user, target_date):
        """
        Get user's latest salary at a specific date
        Returns: salary (Rials) or None
        """
        import jdatetime
        from datetime import date as date_type
        if isinstance(target_date, jdatetime.date):
            target_gregorian = target_date.togregorian()
        elif isinstance(target_date, date_type):
            target_gregorian = target_date
        else:
            # If string, assume it's gregorian
            try:
                from datetime import datetime
                target_gregorian = datetime.strptime(str(target_date), '%Y-%m-%d').date()
            except:
                return None
        
        # Find record where target date is within range
        # or record without date_to (current salary)
        from django.db.models import Q
        salary_record = UserSalaryHistory.objects.filter(
            user=user,
            date_from__lte=target_gregorian
        ).filter(
            Q(date_to__gte=target_gregorian) | Q(date_to__isnull=True)
        ).order_by('-date_from', '-created_at').values('salary').first()

        if salary_record:
            return salary_record.get('salary')
        
        # If no record found, use user's priority_cost
        try:
            priority_cost = getattr(user, 'priority_cost', None)
            if priority_cost:
                return priority_cost
        except:
            pass
        
        return None
    
    @staticmethod
    def get_users_salaries_at_dates(user_date_pairs, users_dict=None):
        """
        Get salaries for multiple users at different dates in one query (bulk optimization)
        Args:
            user_date_pairs: List of tuples (user_id, target_date) or (user, target_date)
            users_dict: Dictionary {user_id: user} for accessing user objects (optional)
        Returns:
            dict: {(user_id, target_date): salary} or {(user_id, target_date): None}
        """
        if not user_date_pairs:
            return {}
        
        from django.db.models import Q
        from datetime import date as date_type
        from datetime import datetime as datetime_type
        import jdatetime
        
        # Convert all dates to gregorian and group by user
        user_dates_map = {}
        result = {}
        date_conversion_map = {}
        
        for user_or_id, target_date in user_date_pairs:
            if not user_or_id or not target_date:
                user_id = user_or_id.id if hasattr(user_or_id, 'id') else user_or_id
                result[(user_id, target_date)] = None
                continue
            
            # Detect user_id from user object
            if isinstance(user_or_id, int):
                user_id = user_or_id
                user = users_dict.get(user_id) if users_dict else None
            elif hasattr(user_or_id, 'id'):
                user_id = user_or_id.id
                user = user_or_id
            else:
                result[(None, target_date)] = None
                continue
            
            # Convert date to gregorian (datetime must be checked before date — datetime is a date subclass)
            if isinstance(target_date, jdatetime.date):
                target_gregorian = target_date.togregorian()
            elif isinstance(target_date, datetime_type):
                target_gregorian = target_date.date()
            elif isinstance(target_date, date_type):
                target_gregorian = target_date
            else:
                try:
                    from datetime import datetime
                    target_gregorian = datetime.strptime(str(target_date), '%Y-%m-%d').date()
                except:
                    result[(user_id, target_date)] = None
                    continue
            
            date_conversion_map[(user_id, target_date)] = target_gregorian
            
            if user_id not in user_dates_map:
                user_dates_map[user_id] = {'user': user, 'dates': []}
            user_dates_map[user_id]['dates'].append((target_gregorian, target_date))
        
        # Get all salary histories for all users in one query (optimized)
        user_ids = list(user_dates_map.keys())
        if not user_ids:
            return result
        
        # Find min and max dates for all users
        all_gregorian_dates = []
        for data in user_dates_map.values():
            all_gregorian_dates.extend([d[0] for d in data['dates']])
        
        if not all_gregorian_dates:
            return result
        
        min_date = min(all_gregorian_dates)
        max_date = max(all_gregorian_dates)
        
        # Get all required salary histories in one query
        all_salaries = UserSalaryHistory.objects.filter(
            user_id__in=user_ids,
            date_from__lte=max_date
        ).filter(
            Q(date_to__gte=min_date) | Q(date_to__isnull=True)
        ).order_by('user_id', '-date_from', '-created_at').values('user_id', 'date_from', 'date_to', 'salary')
        
        # Group salary histories by user
        salaries_by_user = {}
        for salary_record in all_salaries:
            user_id = salary_record['user_id']
            if user_id not in salaries_by_user:
                salaries_by_user[user_id] = []
            salaries_by_user[user_id].append(salary_record)
        
        # For each user and date, find appropriate salary
        for user_id, data in user_dates_map.items():
            user = data['user']
            dates_list = data['dates']
            user_salaries = salaries_by_user.get(user_id, [])
            
            for target_gregorian, original_date in dates_list:
                salary = None
                
                # Search in retrieved salary histories
                for salary_record in user_salaries:
                    date_from = salary_record['date_from']
                    date_to = salary_record['date_to']
                    if date_from <= target_gregorian:
                        if date_to is None or date_to >= target_gregorian:
                            salary = salary_record.get('salary')
                            break
                
                # اگر پیدا نشد، از priority_cost استفاده کن
                # Avoid accessing user.priority_cost directly to prevent extra queries
                if salary is None:
                    try:
                        # Try to get priority_cost from user object if available
                        priority_cost = getattr(user, 'priority_cost', None)
                        if priority_cost:
                            salary = priority_cost
                    except:
                        pass
                
                result[(user_id, original_date)] = salary
        
        return result



def users_queryset_for_salary_history_admin(request_user):
    from accounts.models import User

    if request_user.is_superuser and not getattr(request_user, 'org_id', None):
        return User.objects.order_by('first_name', 'last_name', 'username')
    org = getattr(request_user, 'org', None)
    if org:
        return User.objects.filter(org=org).order_by('first_name', 'last_name', 'username')
    return User.objects.none()


def salary_history_uncovered_ranges(window_start, window_end, salary_intervals):
    """
    Days in [window_start, window_end] not covered by any salary row.
    salary_intervals: list of (date_from, date_to_or_none); None end means through window_end.
    Returns inclusive (gap_start, gap_end) tuples.
    """
    if window_start > window_end:
        return []
    covered = set()
    for df, dte in salary_intervals:
        last = dte if dte is not None else window_end
        if last < window_start or df > window_end:
            continue
        d = max(window_start, df)
        stop = min(window_end, last)
        while d <= stop:
            covered.add(d)
            d += timedelta(days=1)
    gaps = []
    run_start = None
    d = window_start
    while d <= window_end:
        if d not in covered:
            if run_start is None:
                run_start = d
        elif run_start is not None:
            gaps.append((run_start, d - timedelta(days=1)))
            run_start = None
        d += timedelta(days=1)
    if run_start is not None:
        gaps.append((run_start, window_end))
    return gaps


def user_date_joined_as_gregorian_date(user):
    dj = getattr(user, 'date_joined', None)
    if not dj:
        return None
    try:
        g = dj.togregorian()
        return g.date() if hasattr(g, 'date') else g
    except Exception:
        return None


class PreInvoice(TimeGeneral):
    """Pre Invoice"""
    
    PAYMENT_STATUS_CHOICES = [
        ('paid', 'پرداخت شده'),
        ('unpaid', 'پرداخت نشده'),
        ('partial', 'پرداخت جزئی'),
    ]
    FINANCE_STATUS_CHOICES = [
        ('open', 'در انتظار بررسی مالی'),
        ('approved', 'تایید مدیر مالی'),
        ('rejected', 'رد مدیر مالی'),
    ]
    
    PHYSICAL_COPY_STATUS_CHOICES = [
        ('sent', 'ارسال شده است'),
        ('not_sent', 'ارسال نشده'),
        ('pending', 'در انتظار ارسال'),
    ]

    FISCAL_YEAR_CHOICES = [
        ('1398', '1398'),
        ('1399', '1399'),
        ('1400', '1400'),
        ('1401', '1401'),
        ('1402', '1402'),
        ('1403', '1403'),
        ('1404', '1404'),
        ('1405', '1405'),
        ('1406', '1406'),
    ]

    OFFICIAL_TYPE_CHOICES = [
        ('official', 'رسمی'),
        ('unofficial', 'غیر رسمی'),
    ]

    history = HistoricalRecords()
    
    # Basic Information
    invoice_number = models.CharField(max_length=100, blank=True, null=True, verbose_name='شماره فاکتور')
    proforma_invoice_number = models.CharField(max_length=100, verbose_name='شماره پیش فاکتور')
    invoice_date = jmodels.jDateField(verbose_name='تاریخ فاکتور')
    fiscal_year = models.CharField(max_length=10, choices=FISCAL_YEAR_CHOICES, verbose_name='سال مالی')
    invoice_title = models.CharField(max_length=255, verbose_name='عنوان فاکتور')
    client_company = models.CharField(max_length=255, verbose_name='شرکت طرف حساب')
    
    # Financial Information
    amount = models.BigIntegerField(verbose_name='مبالغ (ریال)', help_text='مبلغ به ریال')
    tax_deducted = models.BigIntegerField(null=True, blank=True, verbose_name='مالیات کسر شده (ریال)')
    performance_bond_insurance = models.BigIntegerField(null=True, blank=True, verbose_name='حسن انجام کار (ریال)')
    insurance = models.BigIntegerField(null=True, blank=True, verbose_name='بیمه (ریال)')
    vat = models.BigIntegerField(verbose_name='ارزش افزوده (ریال)')
    invoice_amount_with_vat = models.BigIntegerField(verbose_name='مبلغ فاکتور با احتساب ارزش افزوده (ریال)')
    receivable_amount = models.BigIntegerField(verbose_name='مبلغ دریافتنی (ریال)')
    
    # Additional Information
    taxpayer_system_details = models.TextField(null=True, blank=True, verbose_name='جزئیات ثبت در سامانه مودیان')
    physical_copy_status = models.CharField(max_length=20, choices=PHYSICAL_COPY_STATUS_CHOICES, 
                                           default='not_sent', verbose_name='وضعیت ارسال نسخه فیزیکی')
    letter_number = models.CharField(max_length=100, null=True, blank=True, verbose_name='شماره نامه')
    
    # Relations
    org = models.ForeignKey('accounts.Organization', on_delete=models.CASCADE, null=True, blank=True, related_name='pre_invoices', verbose_name='سازمان')
    project = models.ForeignKey('sdo.Project', on_delete=models.CASCADE, related_name='pre_invoices', verbose_name='پروژه')
    created_by = models.ForeignKey('accounts.User', related_name='created_pre_invoices', on_delete=models.PROTECT, verbose_name='ایجاد توسط')

    # Status
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid', verbose_name='وضعیت پرداخت')
    finance_status = models.CharField(max_length=20, choices=FINANCE_STATUS_CHOICES, default='open', verbose_name='وضعیت تایید مدیر مالی')
    finance_status_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ ثبت وضعیت مدیر مالی')
    payment_completed_at = jmodels.jDateField(
        null=True,
        blank=True,
        verbose_name='تاریخ تکمیل پرداخت',
        help_text='When payment is marked paid; used for payment delay (months) vs invoice date.',
    )
    official_type = models.CharField(max_length=20, choices=OFFICIAL_TYPE_CHOICES, default='official', verbose_name='نوع فاکتور')

    class Meta:
        verbose_name = 'پیش فاکتور'
        verbose_name_plural = 'پیش فاکتورها'
        ordering = ('-invoice_date', '-created_at')
    
    def __str__(self):
        return f"{self.proforma_invoice_number} - {self.invoice_title} - {self.client_company}"
    
    def get_invoice_date(self):
        """Get invoice date formatted"""
        if self.invoice_date:
            if hasattr(self.invoice_date, 'togregorian'):
                return self.invoice_date.strftime("%Y/%m/%d")
            else:
                return date2jalali(self.invoice_date).strftime("%Y/%m/%d")
        return None
    
    def get_amount_formatted(self):
        """Format amount with thousand separators"""
        return f"{self.amount:,}"
    
    def get_vat_formatted(self):
        """Format VAT with thousand separators"""
        return f"{self.vat:,}"
    
    def get_invoice_amount_with_vat_formatted(self):
        """Format invoice amount including VAT"""
        return f"{self.invoice_amount_with_vat:,}"
    
    def get_receivable_amount_formatted(self):
        """Format receivable amount with thousand separators"""
        return f"{self.receivable_amount:,}"
    
    def get_payment_status_color(self):
        """Get payment status color for display"""
        if self.payment_status == 'paid':
            return 'success'
        elif self.payment_status == 'partial':
            return 'warning'
        else:
            return 'danger'

    def get_finance_status_color(self):
        if self.finance_status == 'approved':
            return 'success'
        if self.finance_status == 'rejected':
            return 'danger'
        return 'warning'

    def get_payment_delay_jalali_months(self):
        """
        Non-negative Jalali month difference between invoice_date and payment completion.
        Completion date: payment_completed_at if set, else updated_at (date part).
        """
        import jdatetime

        if self.payment_status != 'paid':
            return None
        inv = self.invoice_date
        if inv is None:
            return None
        inv_j = inv if hasattr(inv, 'year') else jdatetime.date.fromgregorian(date=inv)

        if self.payment_completed_at:
            pc = self.payment_completed_at
            end_j = pc if hasattr(pc, 'year') else jdatetime.date.fromgregorian(date=pc)
        else:
            end_j = jdatetime.date.fromgregorian(date=self.updated_at.date())

        if end_j < inv_j:
            return 0
        return (end_j.year - inv_j.year) * 12 + (end_j.month - inv_j.month)

    def get_outstanding_age_jalali_months(self):
        """Unpaid/partial: Jalali months from invoice_date to today."""
        if self.payment_status == 'paid':
            return None
        import jdatetime

        inv = self.invoice_date
        if inv is None:
            return None
        inv_j = inv if hasattr(inv, 'year') else jdatetime.date.fromgregorian(date=inv)
        today_j = jdatetime.date.today()
        if today_j < inv_j:
            return 0
        return (today_j.year - inv_j.year) * 12 + (today_j.month - inv_j.month)

    def get_payment_issue_months(self):
        """Months to show for delay badge: paid = delay to payment; else = open age."""
        if self.payment_status == 'paid':
            return self.get_payment_delay_jalali_months() or 0
        return self.get_outstanding_age_jalali_months() or 0

    def get_physical_copy_status_color(self):
        """Get physical copy status color"""
        if self.physical_copy_status == 'sent':
            return 'success'
        elif self.physical_copy_status == 'pending':
            return 'warning'
        else:
            return 'secondary'

    def save(self, *args, **kwargs):
        previous_payment_status = None
        if self.pk:
            previous_payment_status = (
                PreInvoice.objects.filter(pk=self.pk).values_list('payment_status', flat=True).first()
            )

        if not self.org_id and getattr(self.created_by, 'org', None):
            self.org = self.created_by.org
        elif not self.org_id and self.project_id and getattr(self.project, 'created_by', None):
            self.org = getattr(self.project.created_by, 'org', None)

        # Any state other than fully paid cannot carry finance approval/rejection.
        if self.payment_status != 'paid':
            self.finance_status = 'open'
            self.finance_status_updated_at = None
        elif previous_payment_status and previous_payment_status != 'paid':
            self.finance_status = 'open'
            self.finance_status_updated_at = None

        super().save(*args, **kwargs)


def max_preinvoice_payment_delay_months_by_project(project_ids):
    """Per project: max months (Jalali) across pre-invoices (open age or paid delay)."""
    if not project_ids:
        return {}
    best = {}
    qs = PreInvoice.objects.filter(project_id__in=project_ids).only(
        'project_id',
        'payment_status',
        'invoice_date',
        'payment_completed_at',
        'updated_at',
    )
    for inv in qs.iterator():
        m = inv.get_payment_issue_months()
        if m <= 0:
            continue
        pid = inv.project_id
        if m > best.get(pid, 0):
            best[pid] = m
    return best
