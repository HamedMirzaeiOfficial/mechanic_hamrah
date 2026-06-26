from django.db import models
from django.urls import reverse
from django_jalali.db import models as jmodels
from accounts.models import User
from sdo.models import Project
from jalali_date import date2jalali
from main.models import General
try:
    from colorfield.fields import ColorField
    HAS_COLORFIELD = True
except ImportError:
    HAS_COLORFIELD = False


class Board(General):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='board', verbose_name='پروژه')
    title = models.CharField(max_length=200, verbose_name='عنوان برد')
    description = models.TextField(blank=True, null=True, verbose_name='توضیحات')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_boards', verbose_name='ایجاد کننده')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'برد'
        verbose_name_plural = 'بردها'
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('board:board-detail', kwargs={'pk': self.pk})

    @property
    def get_created_at_shamsi(self):
        # Use base model formatter to avoid double-conversion edge cases.
        return self.get_created_at()

    def get_tasks_count_by_status(self, status):
        return self.board_tasks.filter(status=status).count()


class BoardTask(General):
    PRIORITY_CHOICES = [
        ('low', 'پایین'),
        ('medium', 'متوسط'),
        ('high', 'بالا'),
        ('urgent', 'فوری'),
    ]

    STATUS_CHOICES = [
        ('todo', 'شروع نشده'),
        ('in_progress', 'در حال انجام'),
        ('done', 'تمام شده'),
    ]

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name='board_tasks', verbose_name='برد')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo', verbose_name='وضعیت')
    title = models.CharField(max_length=200, verbose_name='عنوان کار')
    description = models.TextField(blank=True, null=True, verbose_name='توضیحات')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='board_assigned_tasks', verbose_name='واگذار شده به')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='board_created_tasks', verbose_name='ایجاد کننده')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium', verbose_name='اولویت')
    due_date = jmodels.jDateField(blank=True, null=True, verbose_name='تاریخ سررسید')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')

    class Meta:
        verbose_name = 'کار برد'
        verbose_name_plural = 'کارهای برد'
        ordering = ('order', '-created_at')

    def __str__(self):
        return self.title

    @property
    def get_due_date(self):
        if self.due_date:
            if hasattr(self.due_date, 'togregorian'):
                return self.due_date.strftime('%Y/%m/%d')
            return date2jalali(self.due_date).strftime('%Y/%m/%d')
        return None

    @property
    def is_overdue(self):
        if self.due_date:
            from jdatetime import datetime as jdatetime
            today = jdatetime.now().date()
            return self.due_date < today and self.status != 'done'
        return False
