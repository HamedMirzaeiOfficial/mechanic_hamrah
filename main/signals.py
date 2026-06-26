from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Reward

@receiver(post_save, sender=Reward)
def initial_task(sender, instance, *args, **kwargs):
    if instance.stock == 0 and instance.published:
        instance.published = False
        instance.save()