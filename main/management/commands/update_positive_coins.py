from django.core.management.base import BaseCommand, no_translations
from sdo.models import SubTask
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
from django.db.models import Q, Count, Sum, F
from accounts.models import User, UserCoinHistory
import math


class Command(BaseCommand):
    
    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        yesterday = today - timedelta(days=1)
        users = SubTask.objects.filter(Q(deadline=yesterday) & Q(is_done=True)).\
            exclude(Q(created_date__date=F('deadline')) &\
                    Q(doer=F('assigned_to')) & Q(is_done=True)).\
                        values('assigned_to').annotate(
                            total_self_priority=Sum('priority', filter=Q(doer=F('assigned_to'))),
                            total_other_priority=Sum('priority', filter=~Q(doer=F('assigned_to'))),
                        )
        if users.exists():
            for user in users:
                try:
                    the_user = User.objects.get(Q(pk=user['assigned_to']))
                except Exception as e:
                    print("error", e)
                else:
                    total_self_priority =  user['total_self_priority']
                    total_other_priority =  user['total_other_priority']

                    if total_self_priority is None:
                        total_self_priority = 0

                    if total_other_priority is None:
                        total_other_priority = 0

                    total_self_priority = math.ceil(total_self_priority)
                    total_other_priority = math.ceil(total_other_priority)

                    total_coins = (total_self_priority * 2) + (total_other_priority * 3)
                         
                    if total_coins > 0:
                        new_history = UserCoinHistory(type=1, subject='priority')
                        new_history.user = the_user
                        new_history.coins = total_coins
                        new_history.description = f"با تشکر از همکاری شما. {(total_self_priority * 2)} سکه بابت ساعات کاری که خودتان ثبت کرده‌اید و {(total_other_priority * 3)} سکه بابت ساعت کاری که دیگران برای شما ثبت کرده‌اند تقدیمتان شد."
                        new_history.save()