from django.core.management.base import BaseCommand, no_translations
from accounts.models import User
import time
from wordcloud_fa import WordCloudFa
from config.settings import STATIC_ROOT, BASE_DIR
from sdo.models import Task, SubTask, Comment

class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        separator = ' '
        wc = WordCloudFa(persian_normalize=True, 
                         no_reshape=True, 
                         collocations=False,
                         background_color="white", width=600, height=400)
        
        # --------------- Tasks Wordcloud ---------------
        task_titles = Task.objects.only('title').values_list('title', flat=True)
        task_titles_list = [title for title in task_titles]
        task_titles_str = separator.join(task_titles_list)
        word_cloud = wc.generate(task_titles_str)
        image = word_cloud.to_image()
        image.save(BASE_DIR / 'media/tasks_wordcloud.png')
        # image.save(STATIC_ROOT + '/wordclouds/tasks_wordcloud.png')

        # --------------- SubTasks Wordcloud ---------------
        subtask_titles = SubTask.objects.only('subtask_description').values_list('subtask_description', flat=True)
        subtask_titles_list = [title for title in subtask_titles]
        subtask_titles_str = separator.join(subtask_titles_list)
        word_cloud = wc.generate(subtask_titles_str)
        image = word_cloud.to_image()
        image.save(BASE_DIR / 'media/subtasks_wordcloud.png')
        # image.save(STATIC_ROOT + '/wordclouds/subtasks_wordcloud.png')

        # --------------- Comments Wordcloud ---------------
        comment_messages = Comment.objects.only('message').values_list('message', flat=True)
        comment_messages_list = [title for title in comment_messages]
        comment_messages_str = separator.join(comment_messages_list)
        word_cloud = wc.generate(comment_messages_str)
        image = word_cloud.to_image()
        image.save(BASE_DIR / 'media/comments_wordcloud.png')
        # image.save(STATIC_ROOT + '/wordclouds/comments_wordcloud.png')