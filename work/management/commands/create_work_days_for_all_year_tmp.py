from django.core.management.base import BaseCommand
from accounts.models import User
from work.models import WorkDay
from datetime import timedelta
import jdatetime

class Command(BaseCommand):
    help = "Creating work days for all users for a specific Jalali year (fast with logs)"

    def handle(self, *args, **options):
        target_year = 1405  # سال مورد نظر

        # پیدا کردن آخرین روز سال
        last_day_of_year = 30
        while True:
            try:
                end_of_year = jdatetime.date(target_year, 12, last_day_of_year).togregorian()
            except ValueError:
                last_day_of_year -= 1
            else:
                break

        # اولین روز سال
        start_of_year = jdatetime.date(target_year, 1, 1).togregorian()

        users = User.objects.select_related('org').filter(is_active=True, org__title='sdata')
        total_users = users.count()
        self.stdout.write(self.style.SUCCESS(f"Found {total_users} users."))

        # ایجاد لیست تاریخ‌ها برای یک سال
        date_list = []
        current_date = start_of_year
        while current_date <= end_of_year:
            work_time = 8 if current_date.weekday() != 4 else 0  # جمعه تعطیل
            date_list.append((current_date, work_time))
            current_date += timedelta(days=1)
        total_days = len(date_list)
        self.stdout.write(self.style.SUCCESS(f"Total days to create: {total_days}"))

        # ایجاد WorkDay ها
        all_workdays = []
        for idx, user in enumerate(users, start=1):
            for date, work_time in date_list:
                all_workdays.append(WorkDay(user=user, date=date, work_time=work_time))
            if idx % 10 == 0 or idx == total_users:
                self.stdout.write(f"Prepared work days for {idx}/{total_users} users")

        # bulk_create (می‌توانید batch_size را تغییر دهید)
        WorkDay.objects.bulk_create(all_workdays, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"All work days for {target_year} created successfully!"))