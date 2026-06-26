from django.core.management.base import BaseCommand, no_translations
from accounts.models import User
from jdatetime import datetime as jdatetime
from django.db.models import Q
from main.utils import send_sms

class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = jdatetime.now().date()
        current_month = today.month
        current_day = today.day
        users = User.objects.filter(Q(valid_phone=True) & Q(is_active=True) & Q(birth_date__isnull=False))
        for user in users:
            if today == jdatetime(day=user.birth_date.day, \
                                    month=user.birth_date.month, \
                                        year=today.year).date():
                data = {
                        "receptor": user.phone,
                        "token": user.first_name.replace(" ", "-"),
                        "template": 'sdo-birth-date'
                }
                    
                send_sms(data, 'birth_date', user)