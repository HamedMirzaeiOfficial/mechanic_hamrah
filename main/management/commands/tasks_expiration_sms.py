from django.core.management.base import BaseCommand, no_translations
from sdo.models import UnReedComment
from accounts.models import User
from main.utils import send_sms
from datetime import datetime
import jdatetime
from django.db.models import *


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        expired_items = User.objects.values('pk', 'first_name', 'phone', 'valid_phone')\
            .filter(Q(subtasks__is_done=False) & Q(subtasks__deadline__lt=today) & Q(valid_phone=True)).\
                annotate(expired_tasks=Count('assigned_tasks', \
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