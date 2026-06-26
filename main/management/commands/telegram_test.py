from django.core.management.base import BaseCommand, no_translations
from django.dispatch import receiver
from telegram import Bot
class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        bot_token = '6638713507:AAGPpsmWxZklfvUHBoJi8T-jp1TTiY0r6j4'
        bot = Bot(token=bot_token)
        chat_id = '-1002019422219'  # ID of the recipient's Telegram account
        message = 'wtf'
        bot.send_message(chat_id=chat_id, text=message)
