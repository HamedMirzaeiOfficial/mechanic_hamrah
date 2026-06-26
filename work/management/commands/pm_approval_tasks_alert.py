from django.core.management.base import BaseCommand, no_translations
from django.db.models import Count, Q

from accounts.models import User
from bale_chat.services import get_binding_for_user, send_message_to_bound_user
from main.utils import send_sms


class Command(BaseCommand):
    help = (
        "Notify project managers about count of tasks awaiting their approval. "
        "Recommended schedule: every day at 20:00."
    )

    @no_translations
    def handle(self, *args, **options):
        managers = (
            User.objects.filter(
                is_active=True,
                valid_phone=True,
                projects__isnull=False,
            )
            .annotate(
                awaiting_tasks_count=Count(
                    "awaiting_approval_user_work_tasks",
                    filter=Q(awaiting_approval_user_work_tasks__pm_status="open")
                    & Q(awaiting_approval_user_work_tasks__status="done")
                    & ~Q(awaiting_approval_user_work_tasks__status="deleted"),
                    distinct=True,
                )
            )
            .filter(awaiting_tasks_count__gt=0)
            .distinct()
        )

        dashboard_link = "https://sdo.ir/work/tasks/?all_dates=on&awaiting_approval_me=on"

        for manager in managers:
            first_name = (manager.first_name or "مدیر پروژه").strip()
            awaiting_tasks_count = manager.awaiting_tasks_count

            bale_text = (
                f"سلام {first_name}\n"
                f"{awaiting_tasks_count} تسک در انتظار تایید شما میباشد. "
                f"لطفا از طریق لینک زیر نسبت به بررسی آنها اقدام کنید\n\n"
                f"{dashboard_link}"
            )

            # SMS fallback must happen only when user is not connected to Bale.
            has_bale_binding = get_binding_for_user(manager) is not None
            if has_bale_binding:
                send_message_to_bound_user(manager, bale_text)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Bale sent to username={manager.username} count={awaiting_tasks_count}"
                    )
                )
                continue

            sms_data = {
                "receptor": manager.phone,
                "token": first_name.replace(" ", "-"),
                "token2": awaiting_tasks_count,
                "template": "sdo-need-accept-tasks",
            }
            sms_status = send_sms(sms_data, "need_accept_tasks_alert", manager)
            if sms_status:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"SMS sent to username={manager.username} count={awaiting_tasks_count}"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"SMS failed for username={manager.username} count={awaiting_tasks_count}"
                    )
                )
