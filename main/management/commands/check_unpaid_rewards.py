"""
Django management command to check for unpaid rewards from yesterday 19 to today 19
and send SMS notifications to reward payers in each organization.

This command is designed to run daily at 19:00 via cron job.
"""
from django.core.management.base import BaseCommand, no_translations
from accounts.models import User, Organization
from accounts.models import UserRewardHistory
from main.utils import send_sms
from datetime import datetime, timedelta
import jdatetime
from django.db.models import Q, Count
from django.utils import timezone


class Command(BaseCommand):
    """
    Check unpaid rewards from yesterday 19 to today 19 and send SMS to reward payers.
    
    This command:
    1. Checks all active organizations
    2. Finds unpaid rewards (is_given=False) created from yesterday 19:00 to today 19:00
    3. Sends SMS to users marked as reward payers (is_reward_payer=True) in each organization
    
    Designed to run daily at 11:00 AM via cron job.
    """
    help = 'بررسی جوایز پرداخت نشده از یک روز قبل و ارسال پیامک به پرداخت کنندگان جوایز'

    @no_translations
    def handle(self, *args, **options):
        # Calculate time range: from yesterday 19:00 to today 19:00
        now = timezone.now()
        # Today at 19:00
        today_19am = now.replace(hour=19, minute=0, second=0, microsecond=0)
        # Yesterday at 19:00
        yesterday_19am = today_19am - timedelta(days=1)
        
        # Set the time range for checking (from yesterday 19 to today 19)
        time_from = yesterday_19am
        time_to = today_19am
        
        self.stdout.write(
            self.style.SUCCESS(
                f'بررسی جوایز پرداخت نشده از {time_from.strftime("%Y-%m-%d %H:%M:%S")} '
                f'تا {time_to.strftime("%Y-%m-%d %H:%M:%S")}...'
            )
        )
        
        # Get all active organizations
        organizations = Organization.objects.filter(is_active=True)
        
        # Initialize counters for summary
        total_orgs_checked = 0
        total_sms_sent = 0
        
        # Iterate through each organization
        for org in organizations:
            total_orgs_checked += 1
            # Check unpaid rewards for this organization in the time range
            # Filter: is_given=False (not paid), created_at in time range, user belongs to this org
            unpaid_rewards = UserRewardHistory.objects.filter(
                is_given=False,
                created_at__gte=time_from,
                created_at__lt=time_to,
                user__org=org
            ).select_related('user', 'reward')
            
            unpaid_count = unpaid_rewards.count()
            
            # If there are unpaid rewards, notify reward payers
            if unpaid_count > 0:
                # Get users in this organization who are reward payers
                reward_payers = User.objects.filter(
                    org=org,
                    is_reward_payer=True,
                    valid_phone=True,
                    is_active=True
                )
                
                if reward_payers.exists():
                    # Send SMS to all reward payers
                    for payer in reward_payers:
                        if payer.phone:
                            # Prepare SMS data with template tokens
                            # token: user's first name, token2: count of unpaid rewards
                            data = {
                                "receptor": payer.phone,
                                "token": payer.first_name.replace(" ", "-") if payer.first_name else "کاربر",
                                "token2": str(unpaid_count),
                                "template": 'sdo-unpaid-rewards'
                            }
                            
                            try:
                                # Send SMS notification
                                send_sms(data, 'unpaid_rewards_alert', payer)
                                total_sms_sent += 1
                                self.stdout.write(
                                    self.style.SUCCESS(
                                        f'✓ پیامک به {payer.get_full_name()} ({payer.phone}) ارسال شد. '
                                        f'تعداد جوایز پرداخت نشده: {unpaid_count}'
                                    )
                                )
                            except Exception as e:
                                # Log error if SMS sending fails
                                self.stdout.write(
                                    self.style.ERROR(
                                        f'✗ خطا در ارسال پیامک به {payer.get_full_name()} ({payer.phone}): {str(e)}'
                                    )
                                )
                else:
                    # No reward payers found for this organization
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠ سازمان "{org.title}" دارای {unpaid_count} جایزه پرداخت نشده است اما پرداخت کننده جوایزی ندارد.'
                        )
                    )
            else:
                # No unpaid rewards for this organization
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ سازمان "{org.title}" جایزه پرداخت نشده‌ای ندارد.'
                    )
                )
        
        # Print summary
        self.stdout.write(
            self.style.SUCCESS(
                f'\nبررسی به پایان رسید. '
                f'تعداد سازمان‌های بررسی شده: {total_orgs_checked}, '
                f'تعداد پیامک‌های ارسال شده: {total_sms_sent}'
            )
        )

