from django.core.management.base import BaseCommand, no_translations
from sdo.models import SubTask
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
from django.db.models import Q, Count, Sum
from accounts.models import User
import math
from work.models import WorkTask


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        start_date = today - timedelta(days=7)
        last_30_days = today - timedelta(days=37)
        if jdatetime.today().day == 7:
            users = WorkTask.objects.filter(Q(deadline__range=[last_30_days, start_date]) & \
                Q(is_done=True)).\
                    exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected')).\
                        values('assigned_to').annotate(total_priority=Sum('priority'))
            if users.exists():
                for item in users:
                    try:
                        user = User.objects.get(Q(pk=item['assigned_to']))
                    except Exception as e:
                        pass
                    else:
                        if user.is_main_manager:
                            user.teammate_gifts = User.objects.count() * 10000
                        else:
                            number = math.ceil(item['total_priority'])
                            number_remainder = number % 5
                            if number_remainder:
                                number += 5 - number_remainder
                            user.teammate_gifts = number * 2
                        user.save()