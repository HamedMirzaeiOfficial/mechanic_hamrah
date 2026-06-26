from .models import *
from main.utils import send_sms
from datetime import datetime
import jdatetime
from django.db.models import *


def tasks_interval_checker():
    todos = Task.objects.filter(interval__gt=0)
    for todo in todos:
        todo.interval_countdown -= 1
        if todo.interval_countdown == 0:
            todo.copy()
            todo.interval_countdown = todo.interval
        todo.save()


def unreed_comments_checker():
    today = jdatetime.datetime.today()
    unsent_phones = []
    if True:
        max_time = today - jdatetime.timedelta(seconds=300)
        unreed_comments = UnReedComment.objects.filter(created_at__lt=max_time, sms_sent=0)
        if unreed_comments.exists():
            unreed_comments = unreed_comments.values('user__pk', 'user__phone', 'user__first_name', 'user__valid_phone')\
                .annotate(comments_count=Count('pk'))
            for comment in unreed_comments:
                if comment['user__valid_phone']:
                    data = {
                        "receptor": comment['user__phone'],
                        "token": comment['user__first_name'].replace(" ", "-"),
                        "token2": comment['comments_count'],
                        "template": 'sdo-unreed-comments'
                    }
                
                user_id = comment['user__pk']
                the_user = User.objects.filter(pk=user_id)
                if the_user.exists():
                    the_user = the_user.first()

                    if not send_sms(data, 'unreed_comments', the_user):
                        unsent_phones.append(comment['user__phone'])
            
            if unsent_phones:
                unreed_comments = unreed_comments.exclude(user__phone__in=unsent_phones)
            unreed_comments.update(sms_sent=F('sms_sent')+1)
                

def tasks_expiration_sms():
    today = datetime.today().date()
    expired_items = User.objects.values('pk', 'first_name', 'phone', 'valid_phone')\
        .filter(Q(subtasks__is_done=False) & Q(subtasks__deadline__lt=today) & Q(valid_phone=True)).annotate(
        expired_tasks=Count('assigned_tasks', \
            filter=Q(assigned_tasks__is_completed=False) & \
                    Q(assigned_tasks__deadline__lt=today), distinct=True),
        expired_subtasks=Count('subtasks', \
            filter=Q(subtasks__is_done=False) & Q(subtasks__deadline__lt=today), distinct=True)
    ).order_by()

    if expired_items.exists():
        for item in expired_items:
            if item['valid_phone']:
                data = {
                    "receptor": item['phone'],
                    "token": item['first_name'].replace(" ", "-"),
                    "token2": item['expired_tasks'],
                    "token3": item['expired_subtasks'],
                    "template": 'sdo-expiration-tasks'
                }
                
                user_id = item['pk']
                the_user = User.objects.filter(pk=user_id)
                if the_user.exists():
                    the_user = the_user.first()
                    send_sms(data, 'task_expiration', the_user)