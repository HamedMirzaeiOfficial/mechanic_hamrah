from django.core.management.base import BaseCommand, no_translations
from work.models import WorkTask
from accounts.models import User
from main.utils import send_sms
from datetime import datetime, timedelta
import jdatetime
from django.db.models import *
from django.utils import timezone


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = datetime.today().date()
        this_hour = datetime.today().hour
        if this_hour > 8:
            tomorrow = today + timedelta(days=1)
            tasks = WorkTask.objects.exclude(status='deleted').\
                prefetch_related('labels').\
                    filter(status='added', deadline=tomorrow, labels__title='meet', alert_sent=False)
            for task in tasks:
                user = task.assigned_to
                if user.valid_phone:
                    data = {
                        "receptor": user.phone,
                        "token": task.title.replace(" ", "-"),
                        "token2": task.get_deadline,
                        "token3": task.get_absolute_url(),
                        "template": 'sdo-meet-task-alert'
                    }
                    if send_sms(data, 'meet_alert', user):
                        task.alert_sent = True
                        task.save()

            