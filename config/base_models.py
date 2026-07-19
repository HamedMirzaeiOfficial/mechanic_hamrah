from django.db import models
from jalali_date import datetime2jalali


class TimeGeneral(models.Model):
    """Abstract base model providing created_at and updated_at timestamps."""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ آخرین بروزرسانی')

    def get_created_at(self):
        return datetime2jalali(self.created_at).strftime('%H:%M - %Y/%m/%d')

    get_created_at.short_description = 'تاریخ ایجاد'

    @property
    def get_shamsi_created_at(self):
        return datetime2jalali(self.created_at).strftime('%Y/%m/%d')

    def get_updated_at(self):
        return datetime2jalali(self.updated_at).strftime('%H:%M - %Y/%m/%d')

    get_updated_at.short_description = 'آخرین بروزرسانی'

    class Meta:
        abstract = True
