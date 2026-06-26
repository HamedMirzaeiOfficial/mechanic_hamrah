from django.urls import path
from .views import *

app_name = 'sdo'

urlpatterns = [
    path('management/', ManagementView.as_view(), name="management"),


    # ------------------- Task URLS -------------------
    # path('tasks/', TaskView.as_view(), name="tasks"),
    # path('tasks/card/', task_card_view, name="tasks-card"),
    # path('tasks/<int:pk>/', TaskDetailView.as_view(), name="tasks-detail"),
    # path('tasks/<int:pk>/update/', TaskUpdateView.as_view(), name="tasks-update"),
    # path('tasks/<int:pk>/delete/', TaskDeleteView.as_view(), name="task-delete"),
    # path('tasks/add/', TaskCreateView.as_view(), name="task-add"),
    # path('tasks/search/', task_search_view, name="tasks-search"),
    # path('tasks/<int:pk>/members/', TaskMembersView.as_view(), name="tasks-members"),
    
    # ------------------- SubTask URLS -------------------
    # path('subtasks/', SubTaskView.as_view(), name="subtasks"),

    # path('subtasks/add/', SubTaskCreateView.as_view(), name="subtask-add"),
    # path('subtasks/<int:pk>/delete/', SubtaskDeleteView.as_view(), name="subtask-delete"),
    # path('subtasks/<int:pk>/update/', SubTaskUpdateView.as_view(), name="subtask-update"),

    # ------------------- Project URLS -------------------
    path('projects/', ProjectView.as_view(), name="projects"),
    path('projects/<int:pk>/', ProjectDetailView.as_view(), name="projects-detail"),
    path('projects/<int:pk>/update/', ProjectUpdateView.as_view(), name="projects-update"),
    path('projects/<int:pk>/delete/', ProjectDeleteView.as_view(), name="project-delete"),
    path('projects/add/', ProjectCreateView.as_view(), name="project-add"),
    
    # ------------------- Comment URLS -------------------
    path('comments/add/', CommentCreateView.as_view(), name="comment-add"),


    # ------------------- AtachmentFiles URLS -------------------
    path('atachments/add/', AtachmentCreateView.as_view(), name="atachment-add"),


    # ------------------- Ajax URLS -------------------
    # -------------------------------------------------
    path('tasks/<int:pk>/update/ajax/', TaskUpdateAjaxView.as_view(), name="tasks-update-ajax"),
    path('subtasks/<int:pk>/update/ajax/', SubTaskUpdateAjaxView.as_view(), name="subtask-update-ajax"),
    path('subtasks/<int:pk>/delete/ajax/', SubtaskDeleteViewAjax.as_view(), name="subtask-delete-ajax"),
    path('load/project_users/', load_project_users, name="load-project-users"),
    path('load/project_financial_status/', load_project_financial_status, name="load-project-financial-status"),
    path('subtasks/add/ajax/', SubTaskCreateViewAjax.as_view(), name="subtask-add-ajax"),

    # ------------------- OKRSettings URLS -------------------
    # -------------------------------------------------
    path('okr_settings/', OKRSettingsView.as_view(), name='okr_settings'),

]
