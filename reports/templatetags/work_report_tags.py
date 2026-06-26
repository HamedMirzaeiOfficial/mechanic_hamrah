from django import template
from sdo.models import SubTask
from django.db.models import Q
import jdatetime

register = template.Library()

@register.filter
def get_subtasks(deadline, user_pk):
    deadline = deadline.strftime("%Y/%m/%d").split('/')
    year = int(deadline[0])
    month = int(deadline[1])
    day = int(deadline[2])
    deadline = jdatetime.date(year, month, day).togregorian()

    return SubTask.objects.select_related('taskid', 'taskid__todo_list').filter(Q(is_done=True) & \
                Q(is_final=False) & Q(manager_approval=False) & \
                    Q(assigned_to__pk=user_pk) & \
                        Q(deadline=deadline)).order_by('taskid__todo_list')