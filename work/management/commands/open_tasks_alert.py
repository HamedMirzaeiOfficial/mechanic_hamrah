from django.core.management.base import BaseCommand, no_translations
from work.models import WorkTask
from accounts.models import User
from main.utils import send_sms
from bale_chat.services import send_message_to_bound_user
from datetime import datetime
import jdatetime
from django.db.models import *


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        today_tasks = User.objects.values('pk', 'first_name', 'phone', 'valid_phone')\
            .filter(Q(assigned_work_tasks__is_done=False) & Q(assigned_work_tasks__deadline=today) & \
                    ~Q(assigned_work_tasks__status='deleted') & Q(valid_phone=True)).\
                annotate(expired_tasks=Count('assigned_work_tasks', \
                            filter=Q(assigned_work_tasks__is_done=False) & Q(assigned_work_tasks__deadline=today) & \
                    ~Q(assigned_work_tasks__status__in=['deleted', 'done']), distinct=True)
                            ).order_by()
        
        if today_tasks.exists():
            for item in today_tasks:
                if item['valid_phone'] and item['expired_tasks'] > 0:
                    user_id = item['pk']
                    the_user = User.objects.filter(pk=user_id)
                    if the_user.exists():
                        the_user = the_user.first()
                        bale_text = (
                            f"سلام {item['first_name']}\n"
                            f"شما {item['expired_tasks']} تسک باز با ددلاین امروز دارید."
                        )
                        if not send_message_to_bound_user(the_user, bale_text):
                            data = {
                                "receptor": item['phone'],
                                "token": item['first_name'].replace(" ", "-"),
                                "token2": item['expired_tasks'],
                                "template": 'sdo-daily-subtasks-expiration'
                            }
                            send_sms(data, 'daily_subtask_expiration', the_user)