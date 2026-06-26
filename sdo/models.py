from email.policy import default
from random import choices
from tabnanny import verbose
from django.db import models
import datetime
from datetime import timedelta
from jdatetime import timedelta as jtimedelta
import jdatetime
from django.db.models import Q, Sum, Max, Min
from accounts.models import User, Organization
from main.models import General
from .validators import *
from django.urls import reverse
from django.core.validators import MaxValueValidator, MinValueValidator
import os
from main.utils import get_smart_date
from main.utils import send_sms, TelegramApplManager
from jalali_date import datetime2jalali, date2jalali



class Project(models.Model):
    HEADLINE_CHOICES = [
        ('ticket', 'تیکت'),
        ('task', 'کار'),
        ('meeting', 'جلسه'),
    ]
    is_active = models.BooleanField(default=True)
    # customer = models.ForeignKey('work.Costumer', on_delete=models.CASCADE, null=True)
    title = models.CharField(max_length=200, blank=True, null=True, verbose_name='Category Name', validators=[title_validator])
    created_by = models.ForeignKey(User, related_name='projects', \
        on_delete=models.PROTECT, null=True, blank=True)
    description = models.TextField(default='', blank=True, null=True,verbose_name='Description')
    created_date = models.DateField(verbose_name='Created Date', null=True, blank=True, auto_now_add=True)
    updated_date = models.DateField(verbose_name='Updated Date', null=True, blank=True, auto_now=True)
    invited_users = models.ManyToManyField(User, related_name='invited_projects', blank=True)
    headline = models.CharField(max_length=10, choices=HEADLINE_CHOICES, default="task", verbose_name="نوع رویدادها")
    total_priority = models.PositiveIntegerField(default=0, verbose_name='مجموع ارزش کارها')
    completed_percent = models.PositiveIntegerField(default=0, verbose_name='درصد پیشرفت کارها')
    cost_target = models.PositiveIntegerField(default=0, verbose_name='سقف هزینه هدف هفتگی (تومان)')

    deadline = models.DateField(verbose_name='تاریخ ددلاین', null=True, blank=True)
    cost_limit = models.PositiveIntegerField(default=0, verbose_name='سقف هزینه ماهیانه (تومان)')
    
    def __str__(self):
        return self.title
    
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.__pre_created_by = self.created_by

    def save(self, *args, **kwargs):
        if self.pk:
            if self.__pre_created_by != self.created_by:
                if self.__pre_created_by not in self.invited_users.all():
                    self.invited_users.add(self.__pre_created_by)
                    tasks = self.tasks.values_list('pk', flat=True)
                    SubTask.objects.select_related('taskid').filter(Q(taskid__in=tasks) & Q(is_final=True)).\
                        update(assigned_to=self.created_by)
                    if self.created_by in self.invited_users.all():
                        self.invited_users.remove(self.created_by)
        super(Project, self).save()

    class Meta:
        ordering = ("-created_date", "-id")
        verbose_name = "پروژه"
        verbose_name_plural = "پروژه‌ها"
    
    def get_members(self):
        return (self.invited_users.all() | User.objects.filter(pk=self.created_by.pk)).distinct()
        
    def get_members_count(self):
        count = self.get_members().count()
        if count:
            return count
        return 0

    def get_completed_percent(self):
        all_tasks = self.tasks.count()
        if all_tasks > 0:
            completed_tasks = self.tasks.values('is_completed').filter(is_completed=True).count()
            return round((completed_tasks / all_tasks) * 100)
        return 0

    def get_project_priority(self):
        total_priority = self.tasks.aggregate(Sum('priority'))['priority__sum']
        if total_priority:
            return ('%i' if total_priority == int(total_priority) else '%s') % total_priority
        return 0

    @property
    def get_status(self):
        if not self.tasks.filter(Q(is_completed=False)).exists() and self.tasks.exists():
            return 'completed'

    @property
    def get_headline(self):
        return dict(self.HEADLINE_CHOICES)[self.headline]

    @property
    def get_headline_plural(self):
        if self.headline == 'ticket':
            return 'تیکت‌ها'
        elif self.headline == 'task':
            return 'کارها'
        elif self.headline == 'meeting':
            return 'جلسات'
        else:
            return 'رویداد ناشناخته'


class Task(models.Model):
    title = models.CharField("عنوان کار", max_length=200, null=True, validators=[title_validator])
    description = models.TextField("توضیحات کار", blank=True)
    created_date = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    updated_date = models.DateTimeField("تاریخ آخرین ویرایش", auto_now=True)
    deadline = models.DateField("تاریخ ددلاین", blank=True, null=True)
    completed_date = models.DateField("تاریخ تکمیل شده", blank=True, null=True)
    is_completed = models.BooleanField("کار تکمیل شده", default=False)
    priority = models.FloatField("ارزش کار", blank=True, null=True, default=0)
    important = models.BooleanField("کار مهم", default=False)
    interval = models.IntegerField("کار دوره‌ای", blank=True, null=True)
    interval_countdown = models.IntegerField("روز شمار دوره‌ای", blank=True, null=True)
    is_periodic = models.BooleanField("ایجاد شده توسط دوره‌ای", default=False)
    parent_task = models.ForeignKey('self', on_delete=models.SET_NULL, null=True,\
        blank=True, related_name="+", verbose_name="کار مرجع", help_text="کارهایی که توسط دوره‌ای ایجاد میشوند.")
    created_by = models.ForeignKey(User, related_name='tasks', on_delete=models.CASCADE, null=True, blank=True, verbose_name="ایجاد توسط")
    assigned_to = models.ForeignKey(User, related_name="assigned_tasks", on_delete=models.CASCADE, blank=True, null=True, verbose_name="واگذاری کار")
    todo_list = models.ForeignKey(Project, models.SET_NULL, blank=True, null=True, related_name='tasks', verbose_name="پروژه کار")
    manager_approval_required = models.BooleanField(default=False)
    todo_repeats = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ('-important', 'deadline', 'id')
        verbose_name = "کار"
        verbose_name_plural = "کارها"

    def __str__(self):
        if self.title:
            return self.title + " " + str(self.created_date)
        else:
            return str(self.created_date)

    def get_absolute_url(self):
        return reverse("work:tasks-detail", kwargs={"pk": self.pk})
    
    @property
    def get_project_manager(self):
        return self.todo_list.created_by

    def get_members(self):
        members_id = list(self.subtask.filter(is_done=False).\
            values_list('assigned_to', flat=True).order_by().distinct())
        members_id.append(self.assigned_to.pk)
        return User.objects.filter(pk__in=members_id)

    def get_priority(self):
        if self.priority:
            return ('%i' if self.priority == int(self.priority) else '%s') % self.priority
        return 0

    def get_members_count(self):
        return self.get_members().count()

    def get_sorted_subtasks(self):
        return self.subtask.all()

    def get_jalali_deadline(self):
        if self.deadline:
            return get_smart_date(self.deadline)
        return "بدون تاریخ"

    def get_jalali_created_date(self):
        if self.created_date:
            return jdatetime.date.fromgregorian(date=self.created_date).strftime("%Y/%m/%d")
        return "بدون تاریخ"

    def get_completed_percent(self):
        total_priority = self.subtask.aggregate(Sum('priority'))['priority__sum']
        if total_priority:
            completed_priority = self.subtask.filter(is_done=True).aggregate(Sum('priority'))['priority__sum']
            if not completed_priority:
                completed_priority = 0
            result = round((completed_priority / total_priority) * 100)
            if result == 100:
                all_subtasks_count = self.get_subtasks_count()
                completed_subtasks_count = self.get_completed_subtasks_count()
                if all_subtasks_count == completed_subtasks_count:
                    return 100
                else:
                    return 99
            return round((completed_priority / total_priority) * 100)
        elif self.is_completed:
            return 100
        return 0

    def get_status(self):
        today = datetime.datetime.today().date()
        if self.is_completed:
            return "completed"
        elif self.deadline > today:
            return "doing"
        elif self.deadline == today:
            return "today"
        else:
            return "expired"
        
    def get_completed_subtasks_count(self):
        completed_subtasks = self.subtask.only('pk').values('pk').filter(Q(is_done=True)).count()
        if completed_subtasks:
            return completed_subtasks
        return 0
    
    def copy(self):
        added_deadline = datetime.timedelta(self.interval) * (self.todo_repeats + 1)
        new_task = Task.objects.create(title=self.title, description=self.description,\
             deadline=(self.deadline + added_deadline), \
                 created_by=self.created_by, todo_list=self.todo_list,\
                  assigned_to=self.assigned_to, priority=self.priority, important=self.important,\
                    is_periodic=True, parent_task=self,\
                        manager_approval_required=self.manager_approval_required)

        for subtask in self.subtask.exclude(is_final=True):
            SubTask.objects.create(taskid=new_task, \
                subtask_description=subtask.subtask_description,\
                    doer=subtask.doer, priority=subtask.priority, \
                        assigned_to=subtask.assigned_to, \
                            deadline=(subtask.deadline + added_deadline),\
                                deadline_time=subtask.deadline_time)
        return new_task.id

    def get_subtasks_count(self):
        return self.subtask.only('pk').values('pk').count()

    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.__original_interval = self.interval
            self.__pre_todo_completd = self.is_completed

    def save(self, *args, **kwargs):   
        if self.subtask.exists():
            if self.subtask.filter(is_done=False).exists():
                self.deadline = self.subtask.filter(is_done=False).\
                    aggregate(Min('deadline'))["deadline__min"]
            else:
                self.deadline = self.subtask.aggregate(Max('deadline'))["deadline__max"]

            self.priority = self.subtask.aggregate(Sum('priority'))['priority__sum']
            
        if self.__original_interval != self.interval or not self.pk:
            self.interval_countdown = self.interval

        if self.get_completed_percent() == 100:
            if self.manager_approval_required and not self.subtask.filter(Q(manager_approval=True)):
                project_manager = self.todo_list.created_by
                new_subtask = SubTask(taskid=self, priority=0, deadline=self.deadline + timedelta(days=1))
                new_subtask.subtask_description = 'تایید مدیر پروژه'
                new_subtask.manager_approval = True
                new_subtask.assigned_to = project_manager
                new_subtask.doer = self.assigned_to
                new_subtask.save()

            main_manager = User.objects.filter(is_main_manager=True)
            if main_manager.exists():
                main_manager = main_manager.first()
                self.assigned_to = main_manager

        if self.is_completed and not self.__pre_todo_completd:
            self.subtask.update(is_done=True)

        super(Task, self).save()


class SubTask(models.Model):
    added_to_new = models.BooleanField(default=False)
    taskid = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='subtask', verbose_name="کار")
    subtask_description = models.CharField("توضیحات زیرمجموعه", max_length=200, validators=[title_validator])
    doer = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="ایجاد توسط")
    is_done = models.BooleanField("انجام شده", default=False)
    priority = models.FloatField("ارزش کار", blank=True, null=True, default=1, validators=[MinValueValidator(0), MaxValueValidator(10)])
    deadline = models.DateField("تاریخ ددلاین", default=datetime.date.today, null=True, blank=True) 
    base_deadline = models.DateField(null=True, blank=True)
    deadline_time = models.TimeField("زمان ددلاین", null=True, blank=True)    
    completed_date = models.DateField("تاریخ انجام", null=True, blank=True)
    created_date = models.DateTimeField("تاریخ ایجاد", auto_now_add=True, null=True)
    updated_date = models.DateTimeField("تاریخ آخرین ویرایش", auto_now=True, null=True)
    assigned_to = models.ForeignKey(User, blank=True, null=True, related_name="subtask_assigned_to", 
            related_query_name="subtasks", on_delete=models.SET_NULL, verbose_name="واگذاری زیرمجموعه")
    is_final = models.BooleanField("زیرمجموعه نهایی", default=False)
    manager_approval = models.BooleanField("تایید مدیر پروژه", default=False)
    editing_times = models.PositiveSmallIntegerField(default=0)
    # new_subtask_notif = models.BooleanField(defa)

    class Meta:
        ordering = ("-manager_approval", "-is_final", 'is_done', '-deadline', "-id")
        verbose_name = "زیرمجموعه"
        verbose_name_plural = "زیرمجموعه‌ها"

    def __init__(self, *args, **kwargs):
        super(SubTask, self).__init__(*args, **kwargs)
        self.__prevoius_status = self.is_done
        self.__prevoius_deadline = self.deadline
        self.__prevoius_is_done = self.is_done
        self.__pre_assigned_to = self.assigned_to

    def save(self, *args, **kwargs):
        if self.is_final and self.is_done:
            if User.objects.filter(Q(is_main_manager=True)).exists():
                self.taskid.assigned_to = User.objects.filter(Q(is_main_manager=True)).first()

            
        if not self.completed_date:
            self.completed_date = self.deadline
        if self.is_done:
            if not self.pk or self.__prevoius_status == False:
                self.completed_date = datetime.date.today()

        if self.doer != self.assigned_to and self.__pre_assigned_to != self.assigned_to:
            if self.assigned_to.valid_phone:
                data = {
                        "receptor": self.assigned_to.phone,
                        "token": self.doer.first_name.replace(" ", "-"),
                        "token2": self.taskid.pk,
                        "token3": self.taskid.todo_list.title.replace(" ", "-"),
                        "template": 'sdo-new-subtask'
                }
                send_sms(data, 'new_subtask', self.assigned_to)
        super(SubTask, self).save()

    def get_jalali_deadline(self):
        return get_smart_date(self.deadline)
    
    def get_jalali_base_deadline(self):
        if self.base_deadline:
            return get_smart_date(self.base_deadline)
        return "بدون تاریخ"

    def get_status(self):
        today = datetime.datetime.today().date()
        if self.is_done:
            return "completed"
        elif self.deadline > today:
            return "doing"
        elif self.deadline == today:
            return "today"
        else:
            return "expired"

    def get_priority(self):
        if self.priority:
            return ('%i' if self.priority == int(self.priority) else '%s') % self.priority
        return 0


class Comment(General):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='کاربر', related_name='comments')
    task = models.ForeignKey(Task, on_delete=models.CASCADE, verbose_name='کار', related_name='comments')
    message = models.TextField(verbose_name='پیام')
    seen_by = models.ManyToManyField(User, blank=True, verbose_name='دیده شده توسط', related_name='seen_comments')

    class Meta:
        verbose_name = 'کامنت'
        verbose_name_plural = 'کامنت‌ها'
        ordering =("created_at", )

    def __str__(self):
        return self.user.first_name + " - " + self.message[:30] + "..."

    def get_user_name(self):
        if self.user:
            return self.user.get_full_name()
        return 'Deleted Account'

    def get_username(self):
        if self.user:
            return self.user.get_username()
        return 'Deleted Account'

    def users_remaining(self):
        return UnReedComment.objects.select_related('comment').filter(comment=self).values('user__username', 'user__avatar').distinct()

    def seen_by_all(self):
        if not self.users_remaining():
            return True
        return False


class UnReedComment(General):
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, verbose_name="کامنت", related_name='unreed_comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر', related_name='unreed_comments')
    sms_sent = models.PositiveSmallIntegerField(default=0, verbose_name="پیامک یادآوری")

    class Meta:
        verbose_name = 'کامنت نخوانده'
        verbose_name_plural = 'کامنت‌های خوانده‌نشده'
        ordering = ['comment__task', '-created_at']

    def __str__(self):
        return self.comment.message + self.user.username


class Atachment(General):
    file = models.FileField(upload_to='sdo/atachments/', verbose_name="فایل", validators=[limit_file_size])
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='atachment_files', verbose_name="کار")
    description = models.TextField(null=True, blank=True, verbose_name="توضیحات")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, \
        null=True, related_name='atachment_files', verbose_name="کاربر")

    class Meta:
        verbose_name = 'فایل'
        verbose_name_plural = 'فایل‌ها'
        ordering = ('-created_at',)

    def __str__(self):
        return str(self.file)

    def get_filename(self):
        return os.path.basename(self.file.name)


class TelegramMessage(models.Model):
    id = models.BigIntegerField(primary_key=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    is_sent = models.BooleanField()
    chat_id = models.CharField(max_length=20)
    message = models.TextField()

    objects = TelegramApplManager()

    def __str__(self):
        return self.chat_id

    class Meta:
        managed = False
        db_table = 'bot_telegrammessage'

    @property
    def message_summary(self):
        return self.message[:10]
    

class OKRSettings(General):
    title = models.CharField(max_length=200, verbose_name='عنوان')
    start_date = models.DateField(verbose_name='تاریخ شروع')
    end_date = models.DateField(verbose_name='تاریخ پایان')
    organization = models.ForeignKey(Organization, verbose_name='سازمان مربوطه', related_name='okr_settings', null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = 'شاخص کلیدی عملکرد'
        verbose_name_plural = 'شاخص کلیدی عملکرد'

    
    def __str__(self):
        return self.title
    

class OKRItem(General):
    okr_settings = models.ForeignKey(OKRSettings, on_delete=models.CASCADE, related_name='okr_items', verbose_name='okr مربوطه')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='okr_items', verbose_name='کاربر مربوطه')
    kpi = models.TextField(verbose_name='شاخص کلیدی عملکرد(kpi)')
    target = models.TextField(verbose_name='هدف')
    deadline = models.DateField(verbose_name='مهلت')
    wf = models.IntegerField(verbose_name='وزن kpi')
    progress = models.IntegerField(verbose_name='پیشرفت به درصد')
    achievment = models.IntegerField(verbose_name='مقدار دستیابی به kpi(به درصد)')


    class Meta:
        verbose_name = 'ایتم شاخص کلیدی عملکرد'
        verbose_name_plural = 'ایتم های شاخص کلیدی عملکرد'

    
    def __str__(self):
        return f'{self.user}-{self.get_deadline()}'
    
    def get_deadline(self):
        return date2jalali(self.deadline).strftime('%Y/%m/%d')