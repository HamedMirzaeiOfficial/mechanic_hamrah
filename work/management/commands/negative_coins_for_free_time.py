from django.core.management.base import BaseCommand
from django.utils.timezone import now
from datetime import timedelta
from accounts.models import User
from work.models import WorkDay, WorkTask
from main.utils import send_sms, get_current_week_range
from accounts.models import UserCoinHistory
from persiantools.jdatetime import JalaliDateTime
import random



class Command(BaseCommand):
    help = "Calculate work availability for users in the next 7 days (excluding today)"
    
    messages = [
        "یک ساعت برنامه ریزی می تواند باعث صرفه جویی در انجام 10 ساعت شما شود.", 
        "اگر در برنامه ریزی شکست بخورید، برای شکست برنامه ریزی کرده اید.", 
        "برنامه ریزی باعث می شود تا آینده را به زمان حال بیاورید و آن را تغییر ایجاد کنید.", 
        "برنامه ریزی و آماده سازی مناسب از عملکرد ضعیف جلوگیری می کند.", 
        "برنامه‌ریزی خوب، کلید آینده‌ای بهتر است.",
        "برنامه‌ریزی امروز، موفقیت فرداست.", 
        "برنامه‌ریزی به شما قدرت کنترل زمان می‌دهد.", 
        "تلاش بدون برنامه‌ریزی هدر دادن زمان است.", 
        "برنامه‌ریزی، سرمایه‌گذاری روی آینده است.", 
        "بدون برنامه‌ریزی، سخت‌تر کار می‌کنید، نه هوشمندانه‌تر.", 
        "برنامه‌ریزی یعنی دیدن آینده در امروز.", 
        "برنامه‌ریزی منظم، اضطراب شما را کاهش می‌دهد.", 
    ]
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
                    # negative coin for user
                    # Prepare tokens based on name availability
                    first_name = user.first_name or ""  
                    last_name = user.last_name or ""   

                    # Construct token by conditionally appending last_name
                    token_name = f"{first_name.replace(' ', '-')}"
                    if last_name:
                        token_name += f"-{last_name.replace(' ', '-')}"

                    print(f"کاربر {token_name} دارای {int(free_time)} ساعت وقت آزاد از {total_work_time} ساعت وقت تعیین شده است.")
                    UserCoinHistory.objects.create(type=0, subject='Lack_planning', user=user, coins=100, description=random.choice(self.messages))
