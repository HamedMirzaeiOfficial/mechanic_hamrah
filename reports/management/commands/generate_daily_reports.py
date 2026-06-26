from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction, models
from django.utils import timezone
from jalali_date import date2jalali
import jdatetime as basejdatetime
from datetime import date, timedelta

from work.models import WorkTask
from reports.models import DailyWorkReport, DailyWorkReportItem


class Command(BaseCommand):
    help = "Generate DailyWorkReport and DailyWorkReportItem entries from WorkTask items for all active users (today and yesterday)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            required=False,
            help='Jalali date YYYY/MM/DD. Defaults to today. If provided, only that date will be processed.'
        )

    def handle(self, *args, **options):
        User = get_user_model()
        jalali_date_str = options.get('date')

        # تعیین لیست تاریخ‌ها
        dates_to_process = []

        if jalali_date_str:
            try:
                year, month, day = map(int, jalali_date_str.split('/'))
                target_date = basejdatetime.date(year, month, day).togregorian()
                dates_to_process.append(target_date)
            except Exception as exc:
                self.stderr.write(self.style.ERROR(
                    f"Invalid --date value '{jalali_date_str}'. Use YYYY/MM/DD (Jalali). Error: {exc}"
                ))
                return
        else:
            today = basejdatetime.date.today().togregorian()
            yesterday = today - timedelta(days=1)
            dates_to_process.extend([yesterday, today])

        users = User.objects.filter(is_active=True)
        if not users.exists():
            self.stdout.write(self.style.WARNING("No active users found."))
            return

        for target_gregorian_date in dates_to_process:
            self.stdout.write(f"\nProcessing date: {date2jalali(target_gregorian_date).strftime('%Y/%m/%d')}")

            # Prefetch all reports for this date to avoid N+1 queries
            existing_reports = {
                report.user_id: report 
                for report in DailyWorkReport.objects.filter(
                    report_date=target_gregorian_date,
                    user__in=users
                )
            }

            # Get all tasks for this date in one query with proper filtering
            start_datetime = timezone.make_aware(
                timezone.datetime.combine(target_gregorian_date, timezone.datetime.min.time())
            )
            end_datetime = timezone.make_aware(
                timezone.datetime.combine(target_gregorian_date, timezone.datetime.max.time())
            )

            tasks_qs = (
                WorkTask.objects.select_related('project')
                .filter(
                    assigned_to__in=users,
                    status='done',
                    project__isnull=False,
                    done_at__gte=start_datetime,
                    done_at__lte=end_datetime,
                )
                .exclude(status='deleted')
                .order_by('assigned_to', 'project__title', 'id')
            )

            if not tasks_qs.exists():
                self.stdout.write(self.style.WARNING(f"No tasks found for date {date2jalali(target_gregorian_date).strftime('%Y/%m/%d')}"))
                continue

            # Group tasks by user for efficient processing
            tasks_by_user = {}
            for task in tasks_qs:
                user_id = task.assigned_to.id
                if user_id not in tasks_by_user:
                    tasks_by_user[user_id] = []
                tasks_by_user[user_id].append(task)

            # Process each user's tasks
            for user in users:
                if user.id not in tasks_by_user:
                    self.stdout.write(f"  No tasks found for user: {user.username}")
                    continue

                self.stdout.write(f"  Processing user: {user.username}")

                # Get or create report (use prefetched data when possible)
                if user.id in existing_reports:
                    report = existing_reports[user.id]
                else:
                    report = DailyWorkReport.objects.create(
                        user=user,
                        report_date=target_gregorian_date,
                    )

                user_tasks = tasks_by_user[user.id]
                
                # Prepare bulk operations
                items_to_create = []
                items_to_delete = []

                combined_lines = [
                    '#گزارش_روزانه',
                    date2jalali(target_gregorian_date).strftime('%Y/%m/%d'),
                    f"کاربر: {user.username}",
                    ''
                ]

                for task in user_tasks:
                    project = task.project
                    description = task.description or task.title or ''

                    # Mark existing items for deletion
                    items_to_delete.append((report.id, project.id, task.title))

                    # Prepare new item for creation
                    items_to_create.append(
                        DailyWorkReportItem(
                            report=report,
                            project=project,
                            title=task.title,
                            description=description,
                            time_spent=float(task.priority or 0)
                        )
                    )

                    if '\n' in description:
                        desc_lines = description.splitlines()
                        for line in desc_lines:
                            combined_lines.append(f"پروژه {project.title}: - {line} ({task.priority})")
                    else:
                        combined_lines.append(f"پروژه {project.title}: - {description} ({task.priority})")

                # Perform bulk operations in transaction
                with transaction.atomic():
                    # Delete existing items in bulk - more efficient approach
                    if items_to_delete:
                        # Get all unique report IDs for this user
                        report_ids = {report_id for report_id, _, _ in items_to_delete}
                        # Delete all items for this report and recreate them
                        DailyWorkReportItem.objects.filter(report_id__in=report_ids).delete()

                    # Create new items in bulk
                    if items_to_create:
                        DailyWorkReportItem.objects.bulk_create(
                            items_to_create,
                            ignore_conflicts=True
                        )

                combined_text = "\n".join(combined_lines).rstrip()
                self.stdout.write('\n' + combined_text + '\n')

        self.stdout.write(self.style.SUCCESS('DailyWorkReports generated/updated successfully for all users.'))
