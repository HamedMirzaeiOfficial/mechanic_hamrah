from django.core.management.base import BaseCommand, no_translations
from sdo.models import SubTask
from work.models import WorkTask
from datetime import datetime


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        print("Hellooooooo")
        from_date = datetime(year=2024, month=3, day=20)
        subtasks = SubTask.objects.\
            select_related('taskid', 'taskid__todo_list').\
                filter(deadline__gte=from_date).\
                    exclude(is_final=True).exclude(added_to_new=True)
        subtasks_count = subtasks.count()
        print(f"{subtasks_count} subtasks found.")

        counter = 0
        for subtask in subtasks:
            counter += 1
            new_task = WorkTask()
            new_task.title = subtask.subtask_description
            new_task.created_at = subtask.created_date
            new_task.updated_at = subtask.updated_date
            new_task.project = subtask.taskid.todo_list
            new_task.project_manager = subtask.taskid.todo_list.created_by
            new_task.deadline = subtask.deadline
            new_task.base_deadline = subtask.base_deadline
            new_task.deadline_edits = subtask.editing_times
            new_task.done_at = subtask.completed_date
            new_task.created_by = subtask.doer
            new_task.assigned_to = subtask.assigned_to
            new_task.priority = subtask.priority

            if subtask.is_done:
                new_task.pm_status = 'approved'
                new_task.is_done = True
                new_task.status = 'done'
            else:
                new_task.awaiting_approval_user = subtask.taskid.todo_list.created_by
            new_task.save()
            subtask.added_to_new = True
            subtask.save()
            print(f"{counter} added.")



