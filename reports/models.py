from django.db import models
from jalali_date import datetime2jalali, date2jalali
from .managers import ReportsManager
from main.models import General
from sdo.models import Project
from accounts.models import User



class ProjectCost(models.Model):
    id = models.BigIntegerField(primary_key=True, verbose_name='شناسه')
    project_id = models.BigIntegerField(verbose_name='شناسه پروژه')
    title = models.CharField(max_length=255, verbose_name='نام پروژه')
    actual_pbt = models.FloatField(verbose_name='PBT واقعی')
    updated_time = models.DateTimeField(verbose_name='زمان بروزرسانی', db_column='Update_Time') 

    objects = ReportsManager() 

    class Meta:
        db_table = 'projects_pbt'
        managed = False
        verbose_name = 'هزینه پروژه'
        verbose_name_plural = 'هزینه‌های پروژه'
    
    def __str__(self):
        return self.title

    def get_updated_time(self):
        return date2jalali(self.updated_time).strftime("%H:%M - %Y/%m/%d")
    

class DailyWorkReport(General):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="daily_work_reports")
    report_date = models.DateField(verbose_name="تاریخ گزارش")

    class Meta:
        verbose_name = 'گزارش روزانه'
        verbose_name_plural = 'گزارشات روزانه'
        indexes = [
            models.Index(fields=['report_date', 'user']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.report_date}"

    def get_report_date(self):
        return date2jalali(self.report_date).strftime("%Y/%m/%d")
    

class DailyWorkReportItem(General):
    report = models.ForeignKey(DailyWorkReport, on_delete=models.CASCADE, related_name="items")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="daily_work_reports")
    title = models.CharField(max_length=255, verbose_name="عنوان تسک")
    description = models.TextField(verbose_name="شرح تسک", blank=True, null=True)
    time_spent = models.FloatField(verbose_name="زمان صرف شده")


    class Meta:
        verbose_name = 'ایتم گزارش روزانه'
        verbose_name_plural = 'ایتم‌های گزارش روزانه'
        indexes = [
            models.Index(fields=['report', 'project']),
        ]

    def __str__(self):
        return f"{self.project.title} - {self.report.get_report_date()}"
    