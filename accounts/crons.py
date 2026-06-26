from .models import *
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
from django.db.models import Q


def verification_code_expiration_checker():
    valid_time = jdatetime.now() - jtimedelta(minutes=5)
    veify_codes = VerifyCode.objects.filter(Q(status=1) & Q(created_at__lt=valid_time))
    if veify_codes.exists():
        veify_codes.update(status=0)


def update_user_teammate_gifts():
    return


def update_negative_user_coins():
    return


def update_positive_user_coins():
    return
