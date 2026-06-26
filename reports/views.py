from django.shortcuts import redirect, render, get_object_or_404
from django.views import generic
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.contrib.auth.mixins import LoginRequiredMixin
from sdo.models import *
from datetime import datetime, timedelta
from jalali_date import datetime2jalali, date2jalali
import jdatetime
from django.db.models import *
from accounts.mixins import *
from accounts.models import Organization
from django.db.models import Value as V
from django.db.models.functions import Concat
from accounts.mixins import AdminAccessMixin
from django.contrib.auth.decorators import login_required
import pandas as pd
import jdatetime as basejdatetime
from sdo.utils import get_user_projects
from main.utils import export_excel_dashboard, send_sms, convert_to_gregorian, export_label_work_tasks_excel
import math
from accounts.models import UserMoodHistory
from accounts.utils import get_user_mood_by_number
from work.models import *
from finance.models import UserSalaryHistory
from django.db.models import Avg, Count, IntegerField, Sum, Q, F, ExpressionWrapper, FloatField, Case, When, Value, Prefetch
from django.db.models.functions import Cast, TruncDate
from .models import ProjectCost
import json
from django.core.serializers.json import DjangoJSONEncoder
from datetime import datetime, timedelta
import jdatetime
from django.db.models.functions import Extract
from django.db.models.functions import Cast, ExtractSecond
from .models import DailyWorkReport, DailyWorkReportItem
from django.views.generic import ListView, CreateView, UpdateView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.db.models import Q, Sum
from django.http import JsonResponse
from datetime import datetime, timedelta
import jdatetime as basejdatetime
from .models import DailyWorkReport, DailyWorkReportItem
from sdo.models import User, Project
from work.models import WorkTask
from django.db.models.functions import Coalesce



class WorkReportView(LoginRequiredMixin, AdminAccessMixin, generic.TemplateView):
    template_name = 'reports/work_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        to_date = jdatetime.datetime.today()
        if to_date.hour >= 21:
            to_date = to_date.date()
        else:
            to_date = to_date.date() - timedelta(days=1)
        from_date = to_date - jdatetime.timedelta(days=7)
        dates = []
        while from_date <= to_date:
            dates.append(from_date)
            from_date = from_date + jdatetime.timedelta(days=1)
        context["dates"] = reversed(dates)
        context["users"] = User.objects.filter(Q(pk__in=[187, 72, 161, 74, 188, 195, 94, 179, 105]))
        # context["users"] = User.objects.filter(Q(pk__in=[1,2,3,4,5,6,7,8]))

        return context


class UsersReportView(LoginRequiredMixin, generic.TemplateView):
    model = WorkTask
    template_name = 'reports/users_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.model.objects.all()
        today = datetime.today().date()
        yesterday = today - timedelta(days=1)
        last_7_days = today - timedelta(7)
        last_30_days = today - timedelta(30)
        current_user = self.request.user
        start_date = last_30_days
        end_date = today
        user = self.request.user
        filtered_user_id = self.request.GET.get('user', self.request.user.pk)
        filtered_project_id = self.request.GET.get('project', 'all')    
        start_date_filter = self.request.GET.get('deadline_from', None)    
        end_date_filter = self.request.GET.get('deadline_to', None)  
        user_org = getattr(self.request.user, 'org', None)

        all_tasks_data = WorkTask.objects.exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected'))

        # Apply additional filters
        if filtered_user_id not in ['all', None, '']:
            user = get_object_or_404(User, id=filtered_user_id)
            all_tasks_data = all_tasks_data.filter(assigned_to=user)

        # Apply date filters
        if start_date_filter:
            start_date_filter = start_date_filter.split('/')
            year = int(start_date_filter[0])
            month = int(start_date_filter[1])
            day = int(start_date_filter[2])
            start_date = basejdatetime.date(year, month, day).togregorian()

        if end_date_filter:
            end_date_filter = end_date_filter.split('/')
            year = int(end_date_filter[0])
            month = int(end_date_filter[1])
            day = int(end_date_filter[2])
            end_date = basejdatetime.date(year, month, day).togregorian()

        if start_date_filter or end_date_filter:
            all_tasks_data = all_tasks_data.filter(deadline__range=[start_date, end_date]).order_by('-deadline')
        # SECURITY: never allow cross-org access via ?org=
        if user_org:
            all_tasks_data = all_tasks_data.filter(assigned_to__org=user_org)

        if filtered_project_id.isdigit():
            all_tasks_data = all_tasks_data.filter(project__pk=filtered_project_id)

        # Annotate and reindex the data
        all_tasks_data = all_tasks_data.values('deadline').annotate(total_priority=Sum('priority'))
        
        if all_tasks_data:
            r = pd.date_range(start_date, end_date, name='deadline')
            df = pd.DataFrame(all_tasks_data).set_index('deadline').reindex(r, fill_value=0).reset_index()

            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['total_priority']
            context["all_tasks_data"] = results


        done_tasks_data = WorkTask.objects.exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected') ).filter(is_done=True)

        # Apply additional filters
        if filtered_user_id not in ['all', None, '']:
            user = get_object_or_404(User, id=filtered_user_id)
            done_tasks_data = done_tasks_data.filter(assigned_to=user)
        # SECURITY: never allow cross-org access via ?org=
        if user_org:
            done_tasks_data = done_tasks_data.filter(assigned_to__org=user_org)

        if filtered_project_id.isdigit():
            done_tasks_data = done_tasks_data.filter(project__pk=filtered_project_id)

        # Annotate and reindex the data
        done_tasks_data = done_tasks_data.values('deadline').annotate(total_priority=Sum('priority'))
        if done_tasks_data:
            r = pd.date_range(start_date, end_date, name='deadline')
            df = pd.DataFrame(done_tasks_data).set_index('deadline').reindex(r, fill_value=0).reset_index()

            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['total_priority']
            context["done_tasks_data"] = results

        # Further filtering and context assignment
        users_data = qs.filter(Q(is_done=True) & Q(deadline__range=[start_date, end_date]))
        all_users_data = qs.filter(Q(deadline__range=[start_date, end_date]))
        if user_org:
            users_data = users_data.filter(assigned_to__org=user_org)
            all_users_data = all_users_data.filter(assigned_to__org=user_org)
        users_data = users_data.order_by('-deadline')
        all_users_data = all_users_data.order_by('-deadline')

        users_data_table = all_users_data.prefetch_related('project')

        users_data = users_data.values('deadline').annotate(total_priority=Sum('priority'))
        all_users_data = all_users_data.values('deadline').annotate(total_priority=Sum('priority'))

        user_projects_data = qs.filter(Q(is_done=True) & Q(deadline__range=[start_date, end_date]))
        if user_org:
            user_projects_data = user_projects_data.filter(assigned_to__org=user_org)
        user_projects_data = user_projects_data.select_related('project').values(
            'project',
            'project__title',
        ).annotate(total_priority=Sum('priority')).order_by('-total_priority')

        if self.request.has_admin_access:
            # SECURITY: always stay in current user's organization.
            if user_org:
                context["all_users"] = User.objects.filter(org=user_org).annotate(total_priority=Sum('assigned_work_tasks__priority')).order_by('-total_priority')
            else:
                context["all_users"] = current_user.get_users().annotate(total_priority=Sum('assigned_work_tasks__priority')).order_by('-total_priority')

        if filtered_user_id in ['all', None, '']:
            context["all_projects"] = get_user_projects(current_user)
        else:
            user_projects_data = user_projects_data.filter(assigned_to__pk=filtered_user_id)
            users_data_table = users_data_table.filter(assigned_to__pk=filtered_user_id)
            users_data = users_data.filter(assigned_to__pk=filtered_user_id)
            all_users_data = all_users_data.filter(assigned_to__pk=filtered_user_id)

            the_filtered_user = User.objects.get(pk=filtered_user_id)
            context["the_filtered_user"] = the_filtered_user
            context["filtered_org"] = the_filtered_user.org
            context["all_projects"] = Project.objects.filter(Q(invited_users=the_filtered_user) | Q(created_by=the_filtered_user)).distinct()
            user_assignments = users_data.aggregate(
                self_created=Sum('priority', filter=Q(created_by=the_filtered_user)),
                other_created=Sum('priority', filter=~Q(created_by=the_filtered_user))
            )
            context["user_assignments"] = user_assignments
        

        if filtered_project_id.isdigit():
            the_filtered_project = Project.objects.get(pk=filtered_project_id)
            context["the_filtered_project"] = the_filtered_project
            user_projects_data = user_projects_data.filter(project__pk=filtered_project_id)
            users_data_table = users_data_table.filter(project__pk=filtered_project_id)
            users_data = users_data.filter(project__pk=filtered_project_id)
            all_users_data = all_users_data.filter(project__pk=filtered_project_id)
        # UI/filters might still send ?org=..., but we intentionally ignore it.
        context["all_orgs"] = current_user.get_orgs() if not user_org else [user_org]

        context['start_date'] = date2jalali(start_date).strftime("%Y/%m/%d")
        context['end_date'] = date2jalali(end_date).strftime("%Y/%m/%d")
        context['users_data_table'] = users_data_table
        context['user_projects_data'] = user_projects_data

        if all_users_data.exists():
            priority_avg_all = math.ceil(all_users_data.aggregate(Avg('total_priority'))['total_priority__avg'])
            priority_sum_all = all_users_data.aggregate(Sum('total_priority'))['total_priority__sum']
            context["priority_avg_all"] = ('%i' if priority_avg_all == int(priority_avg_all) else '%s') % priority_avg_all
            context["priority_sum_all"] = ('%i' if priority_sum_all == int(priority_sum_all) else '%s') % priority_sum_all

        if users_data.exists():
            priority_avg = math.ceil(users_data.aggregate(Avg('total_priority'))['total_priority__avg'])
            priority_sum = users_data.aggregate(Sum('total_priority'))['total_priority__sum']
            context["priority_avg"] = ('%i' if priority_avg == int(priority_avg) else '%s') % priority_avg
            context["priority_sum"] = ('%i' if priority_sum == int(priority_sum) else '%s') % priority_sum

        if users_data:
            r = pd.date_range(start_date, end_date, name='deadline').date
            df = pd.DataFrame(users_data).set_index('deadline').reindex(r, fill_value=0).reset_index()

            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['total_priority']
            context["users_data"] = results

        return context


    def get(self, request, *args, **kwargs):
        if request.GET.get('export', None):
            context = self.get_context_data()
            return export_excel_dashboard(context["users_data_table"])
        return super().get(request, *args, **kwargs)


class UserFreeTimeView(LoginRequiredMixin, generic.ListView):
    model = WorkTask
    template_name = 'reports/users_free_times.html'
    context_object_name = 'objects'

    def get_context_data(self, **kwargs):
        user = self.request.user
        today = datetime.today().date()
        start_date = today - timedelta(days=6)
        end_date = today + timedelta(days=7)
        context = super().get_context_data(**kwargs)
        context['org_name'] = user.org
        date_list = [start_date + timedelta(days=x) for x in range(0, (end_date-start_date).days)]    
        context["users"] = self.get_queryset().exclude(status='deleted')\
            .filter(Q(assigned_to__org=user.org)).\
            values('assigned_to').annotate(total_priority=Sum('priority'),
                full_name=Concat('assigned_to__first_name', V(' '), 'assigned_to__last_name'),\
                    work_time=F('assigned_to__work_time'))\
                    .order_by('-total_priority')
        context["date_list"] = date_list
        print(date_list)
        context["users_work_time"] = User.objects.filter(Q(org=user.org)).values('pk', 'work_time').order_by()
        print(context['users_work_time'])
        context["today"] = today
        return context
    
    def get_queryset(self):
        today = datetime.today().date()
        start_date = today - timedelta(days=6)
        end_date = today + timedelta(days=7)
        queryset = super().get_queryset().filter(
            Q(deadline__range=[start_date, end_date])
            ).select_related('assigned_to').values('deadline', 'assigned_to').\
                annotate(total_priority=Sum('priority')).order_by('deadline')

        filtered_user = self.request.GET.get('user', None)
        filtered_org = self.request.GET.get('org', None)

        if filtered_user:
            queryset = queryset.filter(assigned_to__pk=filtered_user)
        return queryset


@login_required
def load_users_of_org(request):
    is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
    if is_ajax:
        orgs_id = request.GET.get('org_id', None)
        # SECURITY: only allow organizations accessible by the requesting user.
        allowed_org_ids = list(request.user.get_orgs().values_list('id', flat=True)) if hasattr(request.user, 'get_orgs') else []

        if orgs_id.isdigit():
            org_id_int = int(orgs_id)
            if (org_id_int not in allowed_org_ids) and not request.user.is_superuser:
                return render(request, "filters/users_select.html", {"all_users": User.objects.none()})

            if request.has_admin_access:
                users = User.objects.filter(Q(org__in=orgs_id))
            elif request.user.is_project_manager:
                manager = request.user
                users = manager.get_users_of_manager().filter(Q(org__in=orgs_id))
            else:
                users = User.objects.none()

            return render(request, "filters/users_select.html", {"all_users": users})
        else:
            if request.has_admin_access:
                return render(request, "filters/users_select.html", {"all_users": User.objects.filter(org__in=allowed_org_ids)})
            elif request.user.is_project_manager:
                manager = request.user
                return render(request, "filters/users_select.html", {"all_users":manager.get_users_of_manager()}) 


@login_required
def load_projects_of_user(request):
    is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
    if is_ajax:
        user_id = request.GET.get('user_id', None)
        if user_id.isdigit():
            if request.has_admin_access:
                projects = Project.objects.filter(Q(invited_users=user_id) | Q(created_by=user_id)).distinct()
            elif request.user.is_project_manager:
                manager = request.user
                if int(user_id) == request.user.pk:
                    projects = Project.objects.filter(Q(invited_users=user_id) | Q(created_by=user_id)).distinct()
                else:
                    projects = manager.projects.filter(Q(invited_users=user_id))

            return render(request, "filters/projects_select.html", {"all_projects":projects})
        else:
            if request.has_admin_access:
                return render(request, "filters/projects_select.html", {"all_projects":Project.objects.all()})
            elif request.user.is_project_manager:
                manager = request.user
                return render(request, "filters/projects_select.html", {"all_projects":manager.projects.all()})
            

class WeeklyReportView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'reports/weekly_reports.html'
    
    def get_context_data(self, **kwargs):
        today = datetime.today().date()
        if today.weekday() == 5:
            start_date = today
        else:
            start_date = today
            while start_date.weekday() !=5:
                start_date = start_date - timedelta(days=1)
        context = super().get_context_data(**kwargs)
        context["weekly_projects_table"] = SubTask.objects.\
            filter(Q(is_done=True) & Q(deadline__range=[start_date, today]) & Q(assigned_to__org=self.request.user.org)).\
                select_related('taskid', 'taskid__todo_list').\
                    annotate(weighted_priority=F('priority') * F('assigned_to__priority_cost')).\
                        values('taskid__todo_list', 'taskid__todo_list__title').\
                        annotate(total_priority_cost=Sum('weighted_priority'),
                                 total_priority_count=Sum('priority'),
                                 cost_target=F('taskid__todo_list__cost_target'),).\
                        order_by('-total_priority_cost')
        
        context["weekly_users_table"] = SubTask.objects.\
            filter(Q(is_done=True) &  Q(deadline__range=[start_date, today]) & Q(assigned_to__org=self.request.user.org)).\
                select_related('assigned_to').\
                values('assigned_to').\
                annotate(total_priority=Sum('priority'),
                         week_priority_target=F('assigned_to__week_priority_target'),
                         half_week_priority_target=F('week_priority_target')/2,
                         first_name=F('assigned_to__first_name'),
                         last_name=F('assigned_to__last_name'),).\
                order_by('-total_priority')
        
        context["start_date"] = date2jalali(start_date).strftime('%Y/%m/%d')
        context["today"] = date2jalali(today).strftime('%Y/%m/%d')
        return context
    

class UsersMoodView(LoginRequiredMixin, AdminAccessMixin, generic.TemplateView):
    template_name = 'reports/moods/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = datetime.today().date()
        
        # Get selected date or use today as default
        selected_date_from = self.request.GET.get('date_from', None)
        selected_date_to = self.request.GET.get('date_to', None)
        if selected_date_from:
            selected_date_from = selected_date_from.split('/')
            year = int(selected_date_from[0])
            month = int(selected_date_from[1])
            day = int(selected_date_from[2])
            selected_date_from = basejdatetime.date(year, month, day).togregorian()
        else:
            selected_date_from = today

        if selected_date_to:
            selected_date_to = selected_date_to.split('/')
            year = int(selected_date_to[0])
            month = int(selected_date_to[1])
            day = int(selected_date_to[2])
            selected_date_to = basejdatetime.date(year, month, day).togregorian()
        else:
            selected_date_to = today
            
        current_user = self.request.user

        # Get filter parameters
        filtered_user_id = self.request.GET.get('user', 'all')
        filtered_org_id = self.request.GET.get('org', None)

        # Base queryset
        base_query = UserMoodHistory.objects.filter(user__org=current_user.org).filter(
            created_at__date__range=[selected_date_from, selected_date_to]
        )

        # Apply user filter if specified
        if filtered_user_id != 'all' and filtered_user_id:
            base_query = base_query.filter(user_id=filtered_user_id)
            context["filtered_user_name"] = User.objects.get(id=filtered_user_id).first_name
        else:
            context["filtered_user_name"] = 'وضعیت حال کل کارمندان'

        context["selected_date_from"] = date2jalali(selected_date_from).strftime("%Y/%m/%d")
        context["selected_date_to"] = date2jalali(selected_date_to).strftime("%Y/%m/%d")

        # Calculate daily averages
        daily_moods = base_query.values('created_at__date').annotate(
            avg_mood=Avg(Cast('mood', IntegerField())),  # 🔄 تبدیل `mood` به عدد
            participants=Count('user', distinct=True)
        ).order_by('-created_at__date')

        if daily_moods:
            # Calculate the overall average mood for the selected date range
            total_avg_mood = sum([day['avg_mood'] for day in daily_moods]) / len(daily_moods)
            # Round the total average mood and convert to integer
            total_avg_mood_int = int(round(total_avg_mood))

            # Pass the calculated average mood to get_user_mood_by_number
            context["user_max_mood"] = get_user_mood_by_number(total_avg_mood_int)

            # Prepare data for chart
            context["mood_data"] = [{
                'date': date2jalali(day['created_at__date']).strftime('%Y/%m/%d'),
                'avg_mood': round(day['avg_mood'], 2),
                'participants': day['participants']
            } for day in daily_moods]

        context["all_users"] = User.objects.filter(org=current_user.org)
        context["is_single_user_filter"] = filtered_user_id != 'all' and filtered_user_id
        print(context["is_single_user_filter"])
        return context


class CoinsHistoryManagementView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    model = User
    template_name = 'reports/coins_history_management.html'
    context_object_name = 'objects'
    paginate_by = 100

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['objects'] = User.objects.filter(is_active=True, org=self.request.user.org).order_by('-coins')
        context['sum_of_all_coins'] = User.objects.filter(is_active=True, org=self.request.user.org).aggregate(Sum('coins'))['coins__sum']
        context['sum_of_all_teammate_gifts'] = User.objects.filter(is_active=True, org=self.request.user.org).aggregate(Sum('teammate_gifts'))['teammate_gifts__sum']
        return context
    

class ProjectsCostsView(LoginRequiredMixin, generic.ListView):
    model = User
    template_name = 'reports/projects_costs.html'
    context_object_name = 'objects'
    paginate_by = 100

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = datetime.today().date()
        
        # Get date filters
        date_from = self.request.GET.get('date_from', None)
        date_to = self.request.GET.get('date_to', None)
        
        # Default to last 30 days if not specified
        if date_from:
            date_from = list(map(int, date_from.split('/')))
            date_from = basejdatetime.date(date_from[0], date_from[1], date_from[2]).togregorian()
        else:
            date_from = today - timedelta(days=30)
        
        if date_to:
            date_to = list(map(int, date_to.split('/')))
            date_to = basejdatetime.date(date_to[0], date_to[1], date_to[2]).togregorian()
        else:
            date_to = today
        
        context['date_from'] = date2jalali(date_from).strftime("%Y/%m/%d")
        context['date_to'] = date2jalali(date_to).strftime("%Y/%m/%d")
        
        # Get filter parameters
        selected_user_id = self.request.GET.get('user', None)
        selected_project_id = self.request.GET.get('project', None)
        
        # Get projects and users based on user permissions (for filter dropdowns)
        if user.is_superuser or user.is_super_admin or user.is_main_manager or user.is_manager:
            # Get projects where created_by belongs to same org
            all_projects_for_filter = Project.objects.filter(created_by__org=user.org)
            all_users = User.objects.filter(org=user.org, is_active=True)
        else:
            user_project_ids = user.projects.values_list('id', flat=True)
            all_projects_for_filter = Project.objects.filter(id__in=user_project_ids)
            all_users = User.objects.filter(id=user.id)
        
        # Store for filter dropdowns
        context['all_projects'] = all_projects_for_filter.order_by('title')
        context['all_users'] = all_users.order_by('first_name', 'last_name')
        context['selected_user_id'] = selected_user_id
        context['selected_project_id'] = selected_project_id
        
        # Apply project filter for query
        all_projects = all_projects_for_filter
        if selected_project_id:
            try:
                all_projects = all_projects.filter(id=int(selected_project_id))
            except (ValueError, TypeError):
                pass
        
        # Get all approved and done tasks in date range
        tasks_filter = {
            'project__in': all_projects,
            'is_done': True,
            'done_at__date__range': [date_from, date_to]
        }
        
        # Apply user filter
        if selected_user_id:
            tasks_filter['assigned_to_id'] = selected_user_id
        
        tasks = WorkTask.objects.filter(**tasks_filter).select_related('assigned_to', 'project')
        
        # Group tasks by project and calculate costs
        projects_dict = {}
        for task in tasks:
            if not task.project:
                continue
                
            project_id = task.project.id
            if project_id not in projects_dict:
                projects_dict[project_id] = {
                    'project': task.project,
                    'total_cost': 0,
                    'total_hours': 0,
                    'tasks_count': 0,
                    'tasks': []
                }
            
            # Calculate cost for this task: priority (hours) × salary from history
            if task.assigned_to and task.priority and task.deadline:
                # Get user salary at task deadline date
                user_salary = UserSalaryHistory.get_user_salary_at_date(
                    task.assigned_to,
                    task.deadline
                ) or 0
                
                if user_salary:
                    task_cost = task.priority * user_salary
                    projects_dict[project_id]['total_cost'] += task_cost
                    projects_dict[project_id]['total_hours'] += task.priority
                    projects_dict[project_id]['tasks_count'] += 1
                    projects_dict[project_id]['tasks'].append({
                        'task': task,
                        'hours': task.priority,
                        'cost_per_hour': user_salary,
                        'task_cost': task_cost
                    })
        
        # Convert to list and sort by total_cost (descending)
        projects_data = list(projects_dict.values())
        projects_data.sort(key=lambda x: x['total_cost'], reverse=True)
        context['objects'] = projects_data
        
        # Calculate totals
        context['total_cost'] = sum(p['total_cost'] for p in projects_data)
        context['total_hours'] = sum(p['total_hours'] for p in projects_data)
        context['total_tasks'] = sum(p['tasks_count'] for p in projects_data)
        
        return context


@login_required
def get_project_cost_details(request, project_id):
    """Get detailed cost breakdown for a project"""
    if request.method != 'GET':
        return JsonResponse({'error': 'Only GET method allowed'}, status=405)
    
    user = request.user
    today = datetime.today().date()
    
    # Get date filters from request
    date_from = request.GET.get('date_from', None)
    date_to = request.GET.get('date_to', None)
    selected_user_id = request.GET.get('user', None)
    
    # Default to last 30 days if not specified
    if date_from:
        date_from = list(map(int, date_from.split('/')))
        date_from = basejdatetime.date(date_from[0], date_from[1], date_from[2]).togregorian()
    else:
        date_from = today - timedelta(days=30)
    
    if date_to:
        date_to = list(map(int, date_to.split('/')))
        date_to = basejdatetime.date(date_to[0], date_to[1], date_to[2]).togregorian()
    else:
        date_to = today
    
    # Get project
    try:
        if user.is_superuser or user.is_super_admin or user.is_main_manager or user.is_manager:
            project = Project.objects.get(id=project_id, created_by__org=user.org)
        else:
            user_project_ids = user.projects.values_list('id', flat=True)
            if project_id not in user_project_ids:
                return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
            project = Project.objects.get(id=project_id)
    except Project.DoesNotExist:
        return JsonResponse({'error': 'پروژه یافت نشد'}, status=404)
    
    # Get all approved and done tasks for this project in date range
    tasks_filter = {
        'project': project,
        'is_done': True,
        'done_at__date__range': [date_from, date_to]
    }
    
    # Apply user filter if provided
    if selected_user_id:
        try:
            tasks_filter['assigned_to_id'] = int(selected_user_id)
        except (ValueError, TypeError):
            pass
    
    tasks = WorkTask.objects.filter(**tasks_filter).select_related('assigned_to')
    
    # Group tasks by user and calculate costs
    users_dict = {}
    for task in tasks:
        if not task.assigned_to:
            continue
            
        if not task.assigned_to or not task.priority or not task.deadline:
            continue
        
        user_id = task.assigned_to.id
        
        # Get user salary at task deadline date
        user_salary = UserSalaryHistory.get_user_salary_at_date(
            task.assigned_to,
            task.deadline
        ) or 0
        
        if user_id not in users_dict:
            users_dict[user_id] = {
                'user': {
                    'id': task.assigned_to.id,
                    'full_name': f"{task.assigned_to.first_name or ''} {task.assigned_to.last_name or ''}".strip() or task.assigned_to.username,
                    'priority_cost': user_salary
                },
                'total_hours': 0,
                'total_cost': 0,
                'tasks_count': 0
            }
        
        # Calculate cost for this task
        if user_salary:
            task_cost = task.priority * user_salary
            users_dict[user_id]['total_cost'] += task_cost
            users_dict[user_id]['total_hours'] += task.priority
            users_dict[user_id]['tasks_count'] += 1
    
    # Convert to list and sort by total_cost (descending)
    users_data = list(users_dict.values())
    users_data.sort(key=lambda x: x['total_cost'], reverse=True)
    
    # Calculate totals
    total_hours = sum(u['total_hours'] for u in users_data)
    total_cost = sum(u['total_cost'] for u in users_data)
    total_tasks = sum(u['tasks_count'] for u in users_data)
    
    return JsonResponse({
        'success': True,
        'project': {
            'id': project.id,
            'title': project.title
        },
        'date_from': date2jalali(date_from).strftime("%Y/%m/%d"),
        'date_to': date2jalali(date_to).strftime("%Y/%m/%d"),
        'users': users_data,
        'totals': {
            'total_hours': total_hours,
            'total_cost': total_cost,
            'total_tasks': total_tasks
        }
    })
    

class WorkTaskUsersReportView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    model = User
    template_name = 'reports/work_task_users_report.html'
    context_object_name = 'users'
    paginate_by = 100

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = datetime.today().date()

        date_from = self.request.GET.get('date_from', None)
        date_to = self.request.GET.get('date_to', None)

        if date_from:
            date_from = list(map(int, date_from.split('/')))
            date_from = basejdatetime.date(date_from[0], date_from[1], date_from[2]).togregorian()
        else:
            date_from = today - timedelta(days=30)

        if date_to:
            date_to = list(map(int, date_to.split('/')))
            date_to = basejdatetime.date(date_to[0], date_to[1], date_to[2]).togregorian()
        else:
            date_to = today

        context['date_from'] = date2jalali(date_from).strftime("%Y/%m/%d")
        context['date_to'] = date2jalali(date_to).strftime("%Y/%m/%d")

        if user.is_superuser or user.is_super_admin or user.is_main_manager or user.is_manager:
            users = User.objects.filter(org=user.org, is_active=True)
        else:
            users = user.get_users()

        # اضافه کردن آمار به کاربران
        users = users.annotate(
            open_tasks=Count('assigned_work_tasks', filter=~Q(assigned_work_tasks__status__in=['deleted'])),
            total_tasks=Count('assigned_work_tasks', filter=~Q(assigned_work_tasks__status__in=['deleted'])),
            project_count=Count('invited_projects', distinct=True),
            total_priority=Sum('assigned_work_tasks__priority', filter=Q(assigned_work_tasks__is_done=True)),
            done_tasks_count=Count(
                'assigned_work_tasks',
                filter=Q(assigned_work_tasks__status='done') & ~Q(assigned_work_tasks__status='deleted'),
                output_field=FloatField()
            ),
            total_task_duration=Sum(
                'assigned_work_tasks__priority',
                filter=Q(assigned_work_tasks__status='done') & ~Q(assigned_work_tasks__status='deleted'),
                output_field=FloatField()
            ),
            avg_task_duration=Case(
                When(done_tasks_count=0, then=Value(0.0)),
                default=ExpressionWrapper(
                    F('total_task_duration') / F('done_tasks_count'),
                    output_field=FloatField()
                )
            ),

            overdue_task_count=Count('assigned_work_tasks', filter=Q(assigned_work_tasks__status='done', assigned_work_tasks__deadline__lt=today)),

            total_valid_tasks=Count('assigned_work_tasks', filter=~Q(assigned_work_tasks__status='deleted')),

            overdue_task_percentage=Case(
                When(total_valid_tasks=0, then=Value(0.0)),
                default=ExpressionWrapper(
                    100.0 * F('overdue_task_count') / F('total_valid_tasks'),
                    output_field=FloatField()
                )
            ),

            avg_deadline_changes=Avg('assigned_work_tasks__deadline_edits', filter=Q(assigned_work_tasks__deadline_edits__gt=0)),
        )

        # پردازش اطلاعات اضافه برای هر کاربر
        for user_obj in users:
            user_obj.project_details = Project.objects.filter(Q(invited_users=user_obj) | Q(created_by=user_obj)).distinct().values('title')

            user_obj.received_coins = WorkTask.objects.filter(assigned_to=user_obj).aggregate(total_coins=Sum('positive_coins'))['total_coins'] or 0

            user_obj.overdue_tasks = WorkTask.objects.filter(assigned_to=user_obj, is_done=False, deadline__lt=today).count()

            user_obj.due_today = WorkTask.objects.filter(assigned_to=user_obj, is_done=False, deadline=today).count()

            changed_deadline_tasks = WorkTask.objects.filter(assigned_to=user_obj, deadline_edits__gt=0)

            if date_from and date_to:
                changed_deadline_tasks = changed_deadline_tasks.filter(updated_at__date__range=[date_from, date_to])

            user_obj.changed_deadline_tasks = changed_deadline_tasks
            user_obj.changed_deadline_count = changed_deadline_tasks.count()

        context['users'] = users
        context['today'] = today
        return context



# ------------------------- reports based on labels ---------------------------------
class LabelListReportView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    model = Label
    template_name = 'reports/label_list_report.html'
    context_object_name = 'labels'

    def get_queryset(self):
        start_date = self.request.GET.get('start_date', None)
        end_date = self.request.GET.get('end_date', None)

        task_filter = Q(worktask__is_done=True)

        if start_date:
            task_filter &= Q(worktask__done_at__date__gte=convert_to_gregorian(start_date))
        
        if end_date:
            task_filter &= Q(worktask__done_at__date__lte=convert_to_gregorian(end_date))

            
        return Label.objects.filter(org=self.request.user.org).annotate(
            done_tasks_count=Count('worktask', filter=task_filter),
            done_tasks_priority=Sum('worktask__priority',  filter=task_filter),
            positive_coins_sum=Sum('worktask__positive_coins',  filter=task_filter),
            negative_coins_sum=Sum('worktask__negative_coins',  filter=task_filter)
        ).order_by('-done_tasks_count')


class LabelWorkTasksView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    template_name = 'reports/label_work_tasks_report.html'
    context_object_name = 'tasks'
    paginate_by = 10

    def get_date_range(self):
        """تاریخ شروع و پایان را از GET می‌گیرد یا پیش‌فرض ۳۱ روز اخیر را برمی‌گرداند"""
        now = datetime.now()
        start_date_str = self.request.GET.get('start_date')
        end_date_str = self.request.GET.get('end_date')

        start_date = convert_to_gregorian(start_date_str) if start_date_str else now - timedelta(days=30)
        end_date = convert_to_gregorian(end_date_str) if end_date_str else now

        return start_date, end_date, start_date_str, end_date_str

    def get_queryset(self):
        label_id = self.kwargs.get('label_id')
        start_date, end_date, _, _ = self.get_date_range()

        task_filters = Q(is_done=True, labels__id=label_id, assigned_to__org=self.request.user.org)
        task_filters &= Q(done_at__date__gte=start_date)
        task_filters &= Q(done_at__date__lte=end_date)

        return WorkTask.objects.filter(task_filters)\
            .select_related('assigned_to')\
            .order_by('-done_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        label = Label.objects.get(id=self.kwargs.get('label_id'))
        start_date, end_date, start_date_str, end_date_str = self.get_date_range()

        # آمار برای چارت
        task_data_qs = (
            WorkTask.objects.filter(
                labels=label,
                assigned_to__org=self.request.user.org,
                is_done=True,
                done_at__date__gte=start_date,
                done_at__date__lte=end_date,
            )
            .annotate(date=TruncDate('done_at'))
            .values('date')
            .annotate(
                count=Count('id'),
                total_priority=Sum('priority'),
                positive_coins_sum=Sum('positive_coins'),
                negative_coins_sum=Sum('negative_coins'),
            )
            .order_by('date')
        )

        task_data = []
        for item in task_data_qs:
            date_obj = item['date']
            if date_obj:
                jdate = jdatetime.date.fromgregorian(date=date_obj)
                item['date'] = jdate.strftime('%Y/%m/%d')
            else:
                item['date'] = ''
            item['total_priority'] = item['total_priority'] or 0
            item['positive_coins_sum'] = item['positive_coins_sum'] or 0
            item['negative_coins_sum'] = item['negative_coins_sum'] or 0
            task_data.append(item)

        context.update({
            'label': label,
            'task_data': task_data,
            'task_data_json': json.dumps(task_data, cls=DjangoJSONEncoder),
            'start_date': start_date_str,
            'end_date': end_date_str,
        })
        return context

    def get(self, request, *args, **kwargs):
        """Handle GET requests, including Excel export"""
        if request.GET.get('export') == 'excel':
            return self.export_to_excel()
        return super().get(request, *args, **kwargs)

    def export_to_excel(self):
        """Export label work tasks report to Excel"""
        label_id = self.kwargs.get('label_id')
        label = Label.objects.get(id=label_id)
        start_date, end_date, _, _ = self.get_date_range()

        task_filters = Q(is_done=True, labels__id=label_id, assigned_to__org=self.request.user.org)
        task_filters &= Q(done_at__date__gte=start_date)
        task_filters &= Q(done_at__date__lte=end_date)

        tasks = WorkTask.objects.filter(task_filters)\
            .select_related('assigned_to')\
            .order_by('-done_at')

        return export_label_work_tasks_excel(tasks, label.title)

# ----------------------- report based on project ------------------------------------
class ProjectWorkSummaryReportView(LoginRequiredMixin, AdminAccessMixin, generic.TemplateView):
    template_name = 'reports/project_work_summary_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        start_date_str = self.request.GET.get('start_date')
        end_date_str = self.request.GET.get('end_date')
        project_id = self.request.GET.get('project_id')

        start_date = convert_to_gregorian(start_date_str) if start_date_str else None
        end_date = convert_to_gregorian(end_date_str) if end_date_str else None

        project = None
        base_filter = Q(assigned_to__org=self.request.user.org)

        if start_date:
            base_filter &= Q(done_at__date__gte=start_date)

        if end_date:
            base_filter &= Q(done_at__date__lte=end_date)

        if project_id and project_id != 'all':
            base_filter &= Q(project_id=project_id)
            project = Project.objects.filter(id=project_id).first()

        approved_tasks = WorkTask.objects.filter(base_filter & Q(status='done') & Q(pm_status='approved')).select_related('assigned_to')
        all_done_tasks = WorkTask.objects.filter(base_filter & Q(status='done')).select_related('assigned_to')

        total_priority = approved_tasks.aggregate(Sum('priority'))['priority__sum'] or 0
        total_all_priority = all_done_tasks.aggregate(Sum('priority'))['priority__sum'] or 0

        user_stats = all_done_tasks.values(
            'assigned_to__id',
            'assigned_to__first_name', 
            'assigned_to__last_name', 
            'assigned_to__username',
        ).annotate(
            approved_total_priority=Coalesce(Sum('priority', filter=Q(pm_status='approved')), 0.0),
            approved_task_count=Count('id', filter=Q(pm_status='approved')),
            all_total_priority=Coalesce(Sum('priority'), 0.0),
            all_task_count=Count('id')
        ).order_by('-all_total_priority')

        context.update({
            'start_date': start_date_str,
            'end_date': end_date_str,
            'project_id': project_id,
            'project': project,
            'user_stats': user_stats,
            'total_priority': total_priority,
            'total_all_priority': total_all_priority,
            'projects': Project.objects.filter(created_by__org=self.request.user.org),
        })
        return context


class DailyWorkReportView(LoginRequiredMixin, generic.View):
    template_name = 'reports/daily_work_report.html'

    def get(self, request, *args, **kwargs):
        context = {}
        user = request.user

        # فیلترها
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')
        selected_user_id = request.GET.get('user')
        selected_project_id = request.GET.get('project')

        if not date_from:
            today_jalali = basejdatetime.datetime.today().date()
            date_from = today_jalali.strftime('%Y/%m/%d')
        if not date_to:
            today_jalali = basejdatetime.datetime.today().date()
            date_to = today_jalali.strftime('%Y/%m/%d')

        context['date_from'] = date_from
        context['date_to'] = date_to
        context['selected_user_id'] = selected_user_id
        context['selected_project_id'] = selected_project_id

        context['users'] = User.objects.filter(org=user.org, is_active=True)
        context['projects'] = Project.objects.filter(created_by__org=user.org)

        # گرفتن داده‌ها و آمار
        reports_data, stats = self.get_reports_data(date_from, date_to, selected_user_id, selected_project_id, user)

        context['reports_data'] = reports_data
        context.update(stats)

        return render(request, self.template_name, context)

    def get_reports_data(self, date_from, date_to, selected_user_id, selected_project_id, user):
        # تبدیل تاریخ جلالی به میلادی
        gregorian_from = basejdatetime.date(*map(int, date_from.split('/'))).togregorian()
        gregorian_to = basejdatetime.date(*map(int, date_to.split('/'))).togregorian()

        # Query بهینه: خروجی ساده با values() برای جلوگیری از ساخت آبجکت‌های مدل
        items_qs = (
            DailyWorkReportItem.objects
            .filter(
                report__report_date__range=[gregorian_from, gregorian_to],
                report__user__org=user.org,
            )
            .values(
                'title', 'description', 'time_spent',
                'project__title',
                'report__report_date',
                'report__user__id', 'report__user__first_name',
                'report__user__last_name', 'report__user__username'
            )
        )

        if selected_user_id:
            items_qs = items_qs.filter(report__user_id=selected_user_id)
        if selected_project_id:
            items_qs = items_qs.filter(project_id=selected_project_id)

        items_qs = items_qs.order_by('-report__report_date', 'report__user__id')

        reports_data = []
        reports_index = {}

        total_time = 0
        total_tasks = 0
        total_reports = set()

        for item in items_qs.iterator(chunk_size=1000):
            key = (item['report__report_date'], item['report__user__id'])
            if key not in reports_index:
                jalali_date = basejdatetime.date.fromgregorian(date=key[0])
                entry = {
                    'date': jalali_date.strftime('%Y/%m/%d'),
                    'gregorian_date': key[0],
                    'projects': {},
                    'total_time': 0,
                    'total_tasks': 0,
                    'user_id': key[1],
                    'user_name': (item['report__user__first_name'] + ' ' + item['report__user__last_name']).strip() or item['report__user__username'],
                }
                reports_data.append(entry)
                reports_index[key] = entry

            entry = reports_index[key]
            project_name = item['project__title']

            if project_name not in entry['projects']:
                entry['projects'][project_name] = {'tasks': [], 'total_time': 0, 'total_tasks': 0}

            entry['projects'][project_name]['tasks'].append({
                'title': item['title'],
                'description': item['description'],
                'time_spent': item['time_spent']
            })

            entry['projects'][project_name]['total_time'] += item['time_spent']
            entry['projects'][project_name]['total_tasks'] += 1
            entry['total_time'] += item['time_spent']
            entry['total_tasks'] += 1

            total_time += item['time_spent']
            total_tasks += 1
            total_reports.add(key)

        stats = {
            'total_time': total_time,
            'total_tasks': total_tasks,
            'total_reports': len(total_reports),
        }

        return reports_data, stats
