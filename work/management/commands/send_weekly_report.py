from django.core.management.base import BaseCommand
from django.db.models import Sum
from persiantools.jdatetime import JalaliDateTime
from work.models import WorkTask
from accounts.models import User  
from main.utils import send_sms
from django.utils.timezone import now
from datetime import timedelta
from main.utils import get_current_week_range


class Command(BaseCommand):
    help = "Send a weekly SMS report about each user's working hours every Friday at 18:00 (Jalali time)."

    def handle(self, *args, **kwargs):
        # Get current Jalali time
        jalali_now = JalaliDateTime.now()
        start_date, end_date = get_current_week_range()

        if jalali_now.weekday() == 5:
            # Query and group tasks by users
            user_hours = WorkTask.objects.filter(
                done_at__range=(start_date, end_date),
                status='done'  
            ).values('assigned_to').annotate(total_hours=Sum('priority'))

            print(user_hours)
            # Send SMS for each user
            for entry in user_hours:
                user_id = entry['assigned_to']
                total_hours = entry['total_hours'] or 0

                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    continue  # Skip if user is missing
                
                # for admin:
                the_admin = User.objects.get(phone='09120912650')
                # Prepare tokens based on name availability
                first_name = user.first_name or ""  
                last_name = user.last_name or ""   

                # Construct token by conditionally appending last_name
                token_name = f"{first_name.replace(' ', '-')}"
                if last_name:
                    token_name += f"-{last_name.replace(' ', '-')}"

                if total_hours != 0:
                    data = {
                        "receptor": the_admin.phone,
                        "token": token_name,
                        "token2": int(total_hours),
                        "template": 'weekly-report-sdo'
                    }
                    send_sms(data, 'weekly_report', the_admin)
                    print(f"{token_name} have {total_hours} time in {start_date} until {end_date}")

            self.stdout.write(self.style.SUCCESS("Weekly report SMS sent to admin for each user."))
        else:
            self.stdout.write("Not the scheduled time for the SMS report.")
