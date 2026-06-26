from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from work.models import WorkTask
from accounts.models import User, UserCoinHistory

import jdatetime
from datetime import datetime



class Command(BaseCommand):

    def handle(self, *args, **options):
        start_date = jdatetime.date(1404, 10, 18).togregorian()
        end_date = jdatetime.date(1404, 11, 4).togregorian()

        tasks = WorkTask.objects.select_related('assigned_to').filter(
            deadline__range=(start_date, end_date),
            negative_coins__gt=0,
        )

        self.stdout.write(f"تعداد تسک‌های مشمول: {tasks.count()}")

        with transaction.atomic():
            for task in tasks:
                user = task.assigned_to

                if not user:
                    continue

                coins_to_return = task.negative_coins

                # ثبت تاریخچه سکه
                UserCoinHistory.objects.create(
                    user=user,
                    coins=coins_to_return,
                    type=1,  # افزایش سکه
                    subject='exp_subtask',
                    message='بازگشت سکه تسک معوق',
                    description=f'بازگشت {coins_to_return} سکه بابت تسک: {task.title}'
                )

                # آپدیت سکه کاربر
                user.coins = (user.coins or 0) + coins_to_return
                user.save(update_fields=['coins'])

                # جلوگیری از تکرار
                task.negative_coins = 0
                task.negative_coins_added = False
                task.save(update_fields=['negative_coins', 'negative_coins_added'])

                self.stdout.write(
                    f"✔️ {coins_to_return} سکه به کاربر {user.id} بازگردانده شد (Task ID: {task.id})"
                )