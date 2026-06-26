from django.core.management.base import BaseCommand, no_translations
from sdo.models import Task
from django.db.models import Q


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        todos = Task.objects.filter(Q(interval__gt=0))
        for todo in todos:
            todo.interval_countdown -= 1
            if todo.interval_countdown == 0:
                todo.copy()
                todo.interval_countdown = todo.interval
                todo.todo_repeats += 1
            todo.save()