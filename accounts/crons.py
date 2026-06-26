from .models import *
from sdo.models import SubTask
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
from django.db.models import Q, Count, Sum
from accounts.models import User
import math


def verification_code_expiration_checker():
    valid_time = jdatetime.now() - jtimedelta(minutes=5)
    veify_codes = VerifyCode.objects.filter(Q(status=1) & Q(created_at__lt=valid_time))
    if veify_codes.exists():
        veify_codes.update(status=0)


def update_user_teammate_gifts():
    today = datetime.today().date()
    last_30_days = today - timedelta(days=30)
    if jdatetime.today().day == 1:
        users = SubTask.objects.filter(Q(deadline__range=[last_30_days, today]) & \
            Q(is_done=True)).values('assigned_to').annotate(total_priority=Sum('priority'))
        if users.exists():
            for item in users:
                try:
                    user = User.objects.get(Q(pk=item['assigned_to']))
                except Exception as e:
                    pass
                else:
                    if user.is_main_manager:
                        user.teammate_gifts = User.objects.count() * 30
                    else:
                        number = math.ceil(item['total_priority'])
                        number_remainder = number % 5
                        if number_remainder:
                            number += 5 - number_remainder
                        user.teammate_gifts = number
                    user.save()


def update_negative_user_coins():
    today = datetime.today().date()
    users = SubTask.objects.filter(Q(deadline__lt=today) & Q(is_done=False) & Q(is_final=False)).\
        values('assigned_to').annotate(amount=Count('pk'))
    for user in users:
        coins = user['amount'] * 5
        try:
            the_user = User.objects.get(Q(pk=user['assigned_to']))
        except Exception as e:
            print("error", e)
        else:
            new_history = UserCoinHistory(type=0, subject='exp_subtask')
            new_history.user = the_user
            new_history.coins = coins
            new_history.save()


def update_positive_user_coins():
    today = datetime.today().date()
    yesterday = today - timedelta(days=1)
    users = SubTask.objects.filter(Q(deadline=yesterday) & Q(is_done=True)).\
        values('assigned_to').annotate(total_priority=Sum('priority'))
    if users.exists():
        for user in users:
            try:
                the_user = User.objects.get(Q(pk=user['assigned_to']))
            except Exception as e:
                print("error", e)
            else:
                if math.ceil(user['total_priority']) > 0:
                    new_history = UserCoinHistory(type=1, subject='priority')
                    new_history.user = the_user
                    new_history.coins = math.ceil(user['total_priority'])
                    new_history.save()