from django.core.management.base import BaseCommand, CommandError
from accounts.models import User, UserCoinHistory
from work.models import WorkTask, TaskSettings
from datetime import datetime, timedelta
import jdatetime
from django.db.models import *


class Command(BaseCommand):
   
    def handle(self, *args, **options):
        # Use yesterday's date since this command runs at 3 AM
        # and we want to check tasks that expired yesterday
        yesterday = (datetime.now() - timedelta(days=1)).date()
        tasks = WorkTask.objects.exclude(Q(status__in=['done','deleted']) | Q(deadline__isnull=True) | Q(assigned_to__isnull=True) | Q(admin_description__isnull=False)).filter(deadline__lte=yesterday)
        tasks.update(status='past_date')

        task_settings = TaskSettings.objects.first()
        if task_settings:
            minus_coins_for_past_date_tasks = task_settings.minus_coins_for_past_date_tasks
        else:
            minus_coins_for_past_date_tasks = 30

        for task in tasks:
            task.negative_coins += minus_coins_for_past_date_tasks
            task.save()
            UserCoinHistory.objects.create(
                type=0,
                subject='exp_subtask',
                user=task.assigned_to,
                coins=minus_coins_for_past_date_tasks,
                description=f'{minus_coins_for_past_date_tasks} سکه بابت معوق شدن کار {task.id}# از شما کسر شد.')
