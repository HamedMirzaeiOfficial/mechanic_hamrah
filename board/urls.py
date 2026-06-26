from django.urls import path
from . import views

app_name = 'board'

urlpatterns = [
    path('', views.BoardListView.as_view(), name='board-list'),
    path('board/<int:pk>/', views.BoardDetailView.as_view(), name='board-detail'),
    path('board/create/', views.BoardCreateView.as_view(), name='board-create'),
    path('board/<int:pk>/update/', views.BoardUpdateView.as_view(), name='board-update'),
    path('board/<int:pk>/delete/', views.BoardDeleteView.as_view(), name='board-delete'),
    path('task/create/<int:board_id>/', views.TaskCreateView.as_view(), name='task-create'),
    path('task/<int:pk>/data/', views.TaskDataView.as_view(), name='task-data'),
    path('task/<int:pk>/update/', views.TaskUpdateView.as_view(), name='task-update'),
    path('task/<int:task_id>/quick-due-date/', views.TaskQuickDueDateUpdateView.as_view(), name='task-quick-due-date'),
    path('task/<int:pk>/delete/', views.TaskDeleteView.as_view(), name='task-delete'),
    path('task/<int:task_id>/move/', views.TaskMoveView.as_view(), name='task-move'),
]

