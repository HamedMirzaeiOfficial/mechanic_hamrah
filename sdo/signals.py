from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from .models import *
from django.db.models import Q, Sum, Max, Min
from datetime import datetime, timedelta
from main.utils import send_sms
import inspect
from django.core.exceptions import ValidationError

@receiver(pre_save, sender=Project)
def update_project(sender, instance, *args, **kwargs):
    instance.title = instance.title.replace(" ", "_")
    instance.title = instance.title.replace("-", "_")
    end_of_title = instance.title.split("__")[-1]
    if instance.created_by:
        if "__" not in instance.title:
            print("nooooot")
            instance.title += "__" + instance.created_by.username
        elif end_of_title != instance.created_by:
            instance.title = instance.title.replace(end_of_title, instance.created_by.username)



@receiver(post_save, sender=Task)
def initial_task(sender, created, instance, *args, **kwargs):
    if created:
        today = datetime.today().date()
        deadline = today + timedelta(days=1)
        project_manager = instance.get_project_manager
        SubTask.objects.create(taskid=instance, \
            doer=instance.created_by, \
                subtask_description="تایید نهایی مدیر پروژه", \
                    deadline=deadline, \
                        assigned_to=project_manager, priority=0, is_final=True)


@receiver(post_delete, sender=SubTask)
def update_task_after_subtask_deleted(sender, instance, *args, **kwargs):
    instance.taskid.save()


@receiver(post_save, sender=SubTask)
def update_task_after_subtask_saved(sender, instance, created, *args, **kwargs):
    task = instance.taskid

    if instance.is_final == False:
        max_deadline = task.subtask.aggregate(Max('deadline'))['deadline__max']
        SubTask.objects.filter(taskid=task, is_final=True).update(deadline=max_deadline)

    if created:
        if task.is_completed or task.get_completed_percent():
            final_subtask = SubTask.objects.select_related('taskid', 'assigned_to').\
                filter(Q(taskid=task) & Q(is_final=True))
            task.is_completed = False
            if final_subtask.exists():
                final_subtask = final_subtask.first()
                task.assigned_to = final_subtask.assigned_to
                final_subtask.is_done = False
                final_subtask.save()
            manager_approval_subtask = SubTask.objects.select_related('taskid', 'assigned_to').\
                filter(Q(taskid=task) & Q(manager_approval=True))
            if manager_approval_subtask.exists():
                manager_approval_subtask.update(is_done=False)
    task.save()


@receiver(pre_save, sender=SubTask)
def update_new_subtask(sender, instance, *args, **kwargs):
    instance.base_deadline = instance.deadline


@receiver(post_save, sender=Comment)
def update_unreed_comments(sender, created ,instance, *args, **kwargs):
    if created:
        seen_by = instance.seen_by.all()
        task_members = instance.task.get_members().exclude(pk__in=seen_by)
        if task_members:
            for member in task_members:
                if member != instance.user:
                    if not UnReedComment.objects.filter(user=member, comment=instance).exists():
                        UnReedComment.objects.create(user=member, comment=instance)
        if '@' in instance.message:
            usernames_list = [ word[1:] for word in instance.message.split() if word.startswith('@') ]
            users = User.objects.filter(username__in=usernames_list)
            if users.exists():
                for user in users:
                    print(user)
                    UnReedComment.objects.create(user=user, comment=instance)