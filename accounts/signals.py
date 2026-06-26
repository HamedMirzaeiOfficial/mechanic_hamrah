from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserCoinHistory, User, UserRewardHistory, UserMoodHistory
import inspect
import jdatetime
from work.models import WorkDay
from datetime import datetime, timedelta



@receiver(post_save, sender=User)
def create_user_work_days(sender, created, instance, **kwargs):
    
    if created:
        user = instance
        jalali_this_year = jdatetime.datetime.today().year
        jalali_this_month = jdatetime.datetime.today().month
        last_day_number = 31
        first_of_the_month = jdatetime.date(year=jalali_this_year, month=jalali_this_month, day=1)
        first_of_the_month = first_of_the_month.togregorian()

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
            

@receiver(post_save, sender=UserCoinHistory)
def update_user_coins(sender, created, instance, **kwargs):
    
    if created:
        if instance.type == 1:
            if instance.coins > 0:
                instance.user.coins += instance.coins
                instance.user.save()

        elif instance.type == 0:
            if instance.coins > 0:
                instance.user.coins -= instance.coins
                instance.user.save()


@receiver(post_save, sender=UserRewardHistory)
def initial_task(sender, created, instance, *args, **kwargs):
    if created:
        reward = instance.reward
        try:
            reward.reduce_stock()
        except:
            pass


@receiver(post_save, sender=UserMoodHistory)
def save_user_mood_coins(sender, created, instance, *args, **kwargs):
    if created:
        for frame_record in inspect.stack():
            if frame_record[3]=='get_response':
                request = frame_record[0].f_locals['request']
                break
            else:
                request = None
        if request:
            # Award coins for saving daily mood (single source of truth)
            UserCoinHistory.objects.create(user=request.user, coins=2, type=1, subject='save_user_mood')
        