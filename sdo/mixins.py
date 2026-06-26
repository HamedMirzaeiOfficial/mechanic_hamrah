from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect, render
from sdo.models import Project
from django.db.models import *

# Only users has task access (invited to projects or admin)
class TodoAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager):
            invited_projects = Project.objects.prefetch_related('invited_users').\
                filter(Q(invited_users__in=[user]) | Q(created_by=user))
            object = self.get_object()
            if object.todo_list not in invited_projects:
                return redirect('work:tasks')
        return super().dispatch(request, *args, **kwargs)


# Only users has task edit access (owner or admin)
class TodoEditAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager):
            object = self.get_object()
            if not (object.created_by == user or object.assigned_to == user):
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)


# Only users has subtask edit access (owner or admin)
class SubtaskEditAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager):
            object = self.get_object()
            if object.doer != user or object.assigned_to != user:
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)



# Only users has task edit access (owner or admin)
class TaskEditAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager or user.is_main_manager):
            object = self.get_object()
            if object.created_by != user and object.assigned_to != user and object.todo_list.created_by != user:
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)


# Only users has project edit access (owner or admin)
class ProjectEditAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager or user.is_main_manager):
            object = self.get_object()
            if object.created_by != user:
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)
    

# Only users has project edit access (owner or admin)
class ProjectDeleteAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_main_manager):
            object = self.get_object()
            return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)


# Only users has project edit access (owner or admin)
class ProjectViewAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not(user.is_superuser or user.is_manager):
            project_manager_users_id = Project.objects.values_list('created_by', flat=True)
            if user.pk not in project_manager_users_id:
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)