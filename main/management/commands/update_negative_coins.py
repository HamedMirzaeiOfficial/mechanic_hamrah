from django.core.management.base import BaseCommand, no_translations
from sdo.models import SubTask
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
from django.db.models import Q, Count, Sum
from accounts.models import User, UserCoinHistory


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        users = SubTask.objects.filter(Q(deadline__lte=today) & Q(is_done=False) & Q(is_final=False)).\
            values('assigned_to').annotate(amount=Count('pk'))
        for user in users:
            coins = user['amount'] * 100
            try:
                the_user = User.objects.get(Q(pk=user['assigned_to']))
            except Exception as e:
                print("error", e)
            else:
                new_history = UserCoinHistory(type=0, subject='exp_subtask')
                new_history.user = the_user
                new_history.coins = coins
                new_history.save()