from django.core.management.base import BaseCommand, CommandError
from accounts.models import User
from work.models import WorkDay
from datetime import datetime, timedelta
import jdatetime


class Command(BaseCommand):
    help = "Creating work days for all users"
   
    def handle(self, *args, **options):
        jalali_this_year = jdatetime.datetime.today().year
        jalali_this_month = jdatetime.datetime.today().month
        last_day_number = 31
        first_of_the_month = jdatetime.date(year=jalali_this_year, month=jalali_this_month, day=1)
        first_of_the_month = first_of_the_month.togregorian()

        users = User.objects.select_related('org').filter(is_active=True, org__title='sdata')

        for user in users:
            errors = True
            while errors:
                try:
                    end_of_year = jdatetime.date(jalali_this_year, 12, last_day_number).togregorian()
                except ValueError:
                    last_day_number -= 1
                else:
                    errors = False
            
            date_counter = first_of_the_month
            while date_counter <= end_of_year:
                work_time = 8
                if date_counter.weekday() == 4:
                    work_time = 0
                WorkDay.objects.get_or_create(user=user, date=date_counter, work_time=work_time)
                
                date_counter = date_counter + timedelta(days=1)
                

