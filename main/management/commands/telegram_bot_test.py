from django.core.management.base import BaseCommand
from telegram import Bot, Update
from telegram.ext import Updater, CommandHandler, CallbackContext

TELEGRAM_BOT_TOKEN = '6638713507:AAGPpsmWxZklfvUHBoJi8T-jp1TTiY0r6j4'

class Command(BaseCommand):
    help = 'Starts the Telegram bot'

    def handle(self, *args, **kwargs):
        def start(update: Update, context: CallbackContext) -> None:
            user_id = update.effective_chat.id
            update.message.reply_text(f'Your chat ID is {user_id}')

        def main():
            bot_token = TELEGRAM_BOT_TOKEN
            updater = Updater(bot_token, use_context=True)

            dp = updater.dispatcher
            dp.add_handler(CommandHandler("start", start))

            updater.start_polling()
            updater.idle()

        main()
