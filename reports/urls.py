from unicodedata import name
from django.urls import path
from .views import *

app_name = 'reports'

urlpatterns = [
    path('weekly', WeeklyReportView.as_view(), name='weekly'),
    path('work/', WorkReportView.as_view(), name='work'),
    path('users/', UsersReportView.as_view(), name='users'),
    path('moods/', UsersMoodView.as_view(), name='moods'),
    path('users/free-times/', UserFreeTimeView.as_view(), name='users-free-times'),
    path('load/users_of_org/', load_users_of_org, name='load-users-org'),
    path('load/projects_of_user/', load_projects_of_user, name='load-projects-user'),
    path('coins_history_management/', CoinsHistoryManagementView.as_view(), name='coins-history-management'),
    path('projects_costs/', ProjectsCostsView.as_view(), name='projects-costs'),
    path('projects_costs/<int:project_id>/details/', get_project_cost_details, name='project-cost-details'),
    path('work_task_users_report/', WorkTaskUsersReportView.as_view(), name='work-task-users-report'),
    path('labels/', LabelListReportView.as_view(), name='label-list-report'),
    path('labels/detail/<int:label_id>/', LabelWorkTasksView.as_view(), name='label-detail-report'),
    path('project_work_summary/', ProjectWorkSummaryReportView.as_view(), name='project-work-summary'),
    path('daily_work_report/', DailyWorkReportView.as_view(), name='daily-work-report'),
]
