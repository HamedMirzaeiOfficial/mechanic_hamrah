from email.policy import default
from random import choices
from django.db import models
from main.models import General
from jalali_date import datetime2jalali, date2jalali


class LiaraBalanceHisory(General):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='liara_balance_histories',
        verbose_name='سازمان',
    )
    balance = models.IntegerField()

    class Meta:
        verbose_name = 'تاریخچه'
        verbose_name_plural = 'تاریخچه اعتبار لیارا'
        ordering = ('-created_at', )

    def __str__(self):
        return str(self.balance)


class KavenegarBalanceHisory(General):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='kavenegar_balance_histories',
        verbose_name='سازمان',
    )
    balance = models.IntegerField()

    class Meta:
        verbose_name = 'تاریخچه'
        verbose_name_plural = 'تاریخچه اعتبار کاوه نگار'
        ordering = ('-created_at', )

    def __str__(self):
        return str(self.balance)


class LiaraProject(General):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='liara_projects',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True)
    status = models.CharField(max_length=30, null=True)
    project_created_at = models.DateTimeField(null=True)
    type = models.CharField(max_length=30, null=True)
    is_deployed = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'سرویس'
        verbose_name_plural = 'سرویس‌های لیارا'
        ordering = ('-created_at', )

    def __str__(self):
        return str(self.title)

    def get_project_created_at(self):
        return datetime2jalali(self.project_created_at).strftime("%H:%M - %Y/%m/%d")
        

class LiaraDatabase(General):
    org = models.ForeignKey(
        'accounts.Organization',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='liara_databases',
        verbose_name='سازمان',
    )
    title = models.CharField(max_length=100, null=True)
    status = models.CharField(max_length=30, null=True)
    db_created_at = models.DateTimeField(null=True)
    type = models.CharField(max_length=30, null=True)
    db_id = models.TextField(null=True)

    class Meta:
        verbose_name = 'دیتابیس'
        verbose_name_plural = 'دیتابیس‌های لیارا'
        ordering = ('-created_at', )

    def __str__(self):
        return str(self.title)

    def get_db_created_at(self):
        return datetime2jalali(self.db_created_at).strftime("%H:%M - %Y/%m/%d")

class LiaraBackups(General):
    pass