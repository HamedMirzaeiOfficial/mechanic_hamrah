from django.core.management.base import BaseCommand
from accounts.models import User
from work.models import WorkDay, WorkTask
from main.utils import get_current_week_range
from persiantools.jdatetime import JalaliDateTime
from bale_chat.services import send_message_to_bound_user



class Command(BaseCommand):
    help = "Calculate work availability for users in the this week"

    def handle(self, *args, **kwargs):
        jalali_now = JalaliDateTime.now()
        start_date, end_date = get_current_week_range()

        if jalali_now.weekday() == 0:
            users = User.objects.filter(is_active=True)

            for user in users:
                workdays = WorkDay.objects.filter(user=user, date__range=(start_date, end_date))
                
                total_work_time = sum(workday.work_time for workday in workdays)

                tasks = WorkTask.objects.filter(
                    assigned_to=user, deadline__range=(start_date, end_date)
                ).exclude(status='deleted')
                total_task_time = sum(task.priority for task in tasks if task.priority)

                # Calculate free time
                free_time = total_work_time - total_task_time

                # if 50 or more than 50 percent of time free:
                if total_work_time != 0 and free_time >= total_work_time / 2:
                    # Admin user with phone number '09120912650'
                    the_admin = User.objects.get(phone='09120912650')

                    # Prepare tokens based on name availability
                    first_name = user.first_name or ""  
                    last_name = user.last_name or ""   

                    # Construct token by conditionally appending last_name
                    token_name = f"{first_name.replace(' ', '-')}"
                    if last_name:
                        token_name += f"-{last_name.replace(' ', '-')}"

                    # for admin (Bale only):
                    admin_bale_text = (
                        f"گزارش هفتگی ظرفیت کاربر\n"
                        f"کاربر: {token_name}\n"
                        f"زمان آزاد: {int(free_time)} ساعت از {total_work_time} ساعت"
                    )
                    send_message_to_bound_user(the_admin, admin_bale_text)
                    
                    # for user (Bale only):
                    bale_text = (
                        f"سلام {first_name or 'کاربر گرامی'}\n"
                        f"در این هفته {int(free_time)} ساعت زمان آزاد از {total_work_time} ساعت ثبت شده دارید."
                    )
                    send_message_to_bound_user(user, bale_text)
                    print(f"کاربر {token_name} دارای {int(free_time)} ساعت وقت آزاد از {total_work_time} ساعت وقت تعیین شده است.")
