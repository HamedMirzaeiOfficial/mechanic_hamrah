from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserCoinHistory, User, UserRewardHistory, UserMoodHistory
import inspect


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
        