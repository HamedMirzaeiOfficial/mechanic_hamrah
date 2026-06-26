from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from bale_chat.models import RequestLog
from bale_chat.utils import _send_and_log


class Command(BaseCommand):
    help = "Retry failed requests that are marked as retryable."

    def handle(self, *args, **options):
        now = timezone.now()
        # انتخاب فقط درخواست‌هایی که: 
        #  - به‌تازگی کمتر از ۱۵ دقیقه (یا هر بازه دلخواه) تلاش شده‌اند
        #  - هنوز موفق نشده‌اند
        #  - تعداد تلاش کمتر از حد مجاز
        pending = RequestLog.objects.filter(
            success=False,
            retryable=True,
            attempts__lt=5,
            last_attempt__lt=now - timedelta(minutes=2),
        )
        self.stdout.write(f"درحال تلاش برای {pending.count()} درخواست...")

        for log in pending:
            self.stdout.write(f"تلاش {log.attempts+1} برای {log.url}")

            resp = _send_and_log(
                method=log.method,
                url=log.url,
                headers=log.headers,
                json=log.body if log.body else None,
                data=None,                     # فقط در صورت استفاده از data
            )

            if resp:
                # اگر موفق شد، رکورد را به‌روز می‌کنیم
                log.success = True
                log.status_code = resp.status_code
                log.response = resp.json() if isinstance(resp.json(), (dict, list)) else resp.text
                log.error_msg = None
                log.attempts += 1
                log.last_attempt = timezone.now()
                log.save(update_fields=['success','status_code','response','error_msg','attempts','last_attempt'])
                self.stdout.write(self.style.SUCCESS(f"✔️ موفق: {log.url}"))
            else:
                # اگر هنوز شکست خورده، تعداد تلاش را می‌افزاییم
                log.attempts += 1
                log.last_attempt = timezone.now()
                log.save(update_fields=['attempts','last_attempt'])
                self.stdout.write(self.style.WARNING(f"✖️ هنوز خطا: {log.url}"))