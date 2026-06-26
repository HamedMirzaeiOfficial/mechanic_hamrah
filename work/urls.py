from django.urls import path
from .views import *

app_name = 'work'

urlpatterns = [
    path('tasks/', WorkTaskView.as_view(), name="tasks"),
    path('tasks/project-meta/', WorkProjectMetaAjaxView.as_view(), name="project-meta-ajax"),
    path('tasks/add/', WorkTaskAddView.as_view(), name="add-task"),
    path('tasks/<int:task_id>/attachments/add/ajax/', WorkTaskAttachmentCreateAjaxView.as_view(), name="task-attachment-add-ajax"),
    path('tasks/<int:task_id>/attachments/<int:attachment_id>/delete/ajax/', WorkTaskAttachmentDeleteAjaxView.as_view(), name="task-attachment-delete-ajax"),
    path('tasks/<int:pk>/update/ajax/', WorkTaskUpdateAjaxView.as_view(), name="update-task-ajax"),
    path('tasks/<int:pk>/update/', WorkTaskUpdateView.as_view(), name="update-task"),
    path('days/', WorkDayView.as_view(), name="work-days"),

    path('labels/', LabelListView.as_view(), name='labels'),
    path('labels/export/', LabelExportExcelView.as_view(), name='labels-export'),
    path('labels/create/', LabelCreateView.as_view(), name='label_create'),
    path('labels/<int:pk>/edit/', LabelUpdateView.as_view(), name='label_edit'),
    path('labels/<int:pk>/delete/', LabelDeleteView.as_view(), name="label_delete"),


]