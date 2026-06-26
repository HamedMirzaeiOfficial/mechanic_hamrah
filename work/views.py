from django.contrib import messages
from django.forms import BaseModelForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views import generic, View
from django.urls import reverse_lazy, reverse
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.mixins import ContentCreatorAccessMixin
from sdo.models import *
from datetime import datetime, timedelta
import jdatetime as basejdatetime
from django.db.models import *
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from . models import *
from . utils import months, days
from dateutil.relativedelta import relativedelta
import jdatetime
from django.core.paginator import Paginator
from django.test import RequestFactory
from urllib.parse import urlparse
from bale_chat.services import send_message_to_bound_user
from finance.models import FinancialEntry, PreInvoice, UserSalaryHistory
from django.template.loader import render_to_string
from django.core.exceptions import SuspiciousOperation


def _task_modal_ajax_errors(form):
    messages_list = []
    for field, error_list in form.errors.items():
        for err in error_list:
            messages_list.append(str(err) if field == '__all__' else f'{field}: {err}')
    return JsonResponse({'ok': False, 'errors': messages_list}, status=400)


def _task_modal_ajax_ok(message, task_id=None):
    payload = {'ok': True, 'message': message}
    if task_id is not None:
        payload['task_id'] = task_id
    return JsonResponse(payload)


_task_list_rf = RequestFactory()


def _current_jalali_month_range():
    today_jalali = jdatetime.date.today()
    first_day = jdatetime.date(today_jalali.year, today_jalali.month, 1)
    last_day_number = 31
    while last_day_number >= 28:
        try:
            last_day = jdatetime.date(today_jalali.year, today_jalali.month, last_day_number)
            return first_day, last_day
        except ValueError:
            last_day_number -= 1
    return first_day, first_day


def _get_project_loss_warning_ids(project_ids):
    """
    Same monthly P&L rule as _get_project_financial_status: pre-invoices dated in the
    current Jalali month (all registered amounts; no payment/finance-approval filter)
    versus this month's approved expenses plus estimated task salary cost.
    """
    if not project_ids:
        return set()

    month_start, month_end = _current_jalali_month_range()
    preinvoice_totals = {
        row['project_id']: row['total_amount'] or 0
        for row in PreInvoice.objects.filter(
            project_id__in=project_ids,
            invoice_date__range=[month_start, month_end],
        ).values('project_id').annotate(total_amount=Sum('receivable_amount'))
    }
    financial_expense_totals = {
        row['project_id']: row['total_amount'] or 0
        for row in FinancialEntry.objects.filter(
            project_id__in=project_ids,
            entry_type='expense',
            pm_status='approved',
            date__range=[month_start, month_end],
        ).exclude(admin_status='rejected').values('project_id').annotate(total_amount=Sum('amount'))
    }
    task_salary_cost_totals = {
        project_id: _get_project_monthly_task_salary_cost(project_id, month_start, month_end)
        for project_id in project_ids
    }
    return {
        project_id for project_id in project_ids
        if preinvoice_totals.get(project_id, 0) > 0 and (
            financial_expense_totals.get(project_id, 0) + task_salary_cost_totals.get(project_id, 0)
        ) >= preinvoice_totals.get(project_id, 0)
    }


def _get_task_context_projects(user):
    user_org = getattr(user, 'org', None)
    if not user_org:
        return Project.objects.none()
    if user.is_main_manager:
        return Project.objects.filter(
            Q(created_by__org=user_org) | Q(invited_users__org=user_org)
        ).distinct()
    return Project.objects.filter(Q(invited_users=user) | Q(created_by=user)).distinct()


def _get_project_monthly_task_salary_cost(project_id, month_start, month_end):
    month_start_greg = month_start.togregorian()
    month_end_greg = month_end.togregorian()
    tasks = WorkTask.objects.filter(
        project_id=project_id,
        assigned_to__isnull=False,
        status='done',
        done_at__date__gte=month_start_greg,
        done_at__date__lte=month_end_greg,
    ).exclude(status='deleted').exclude(
        Q(pm_status='rejected') | Q(admin_status='rejected')
    )

    tasks_data = list(tasks.values_list('assigned_to_id', 'priority', 'deadline'))
    if not tasks_data:
        return 0

    user_ids = {row[0] for row in tasks_data if row[0]}
    users_dict = {u.id: u for u in User.objects.filter(id__in=user_ids)} if user_ids else {}
    user_date_pairs = []
    task_priorities = []
    for assigned_to_id, priority, deadline in tasks_data:
        if not assigned_to_id or not priority or not deadline:
            continue
        if assigned_to_id not in users_dict:
            continue
        user_date_pairs.append((assigned_to_id, deadline))
        task_priorities.append(priority)

    if not user_date_pairs:
        return 0

    salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(user_date_pairs, users_dict)
    total_salary_cost = 0
    for (user_id, deadline), priority in zip(user_date_pairs, task_priorities):
        user_salary = salaries_dict.get((user_id, deadline))
        if user_salary:
            total_salary_cost += priority * user_salary
    return total_salary_cost


def _get_project_financial_status(project_id):
    """
    Current Jalali month: sum receivable on pre-invoices with invoice_date in the month
    (registered forecast; payment / finance approval not required), minus this month's
    approved financial expenses and monthly task salary cost estimate.
    """
    month_start, month_end = _current_jalali_month_range()
    preinvoice_total = (
        PreInvoice.objects.filter(
            project_id=project_id,
            invoice_date__range=[month_start, month_end],
        ).aggregate(total_amount=Sum('receivable_amount')).get('total_amount') or 0
    )

    financial_expense_total = (
        FinancialEntry.objects.filter(
            project_id=project_id,
            entry_type='expense',
            pm_status='approved',
            date__range=[month_start, month_end],
        ).exclude(admin_status='rejected').aggregate(total_amount=Sum('amount')).get('total_amount') or 0
    )

    task_salary_cost_total = _get_project_monthly_task_salary_cost(project_id, month_start, month_end)
    expense_total = financial_expense_total + task_salary_cost_total
    net_amount = preinvoice_total - expense_total

    if net_amount < 0:
        return {
            'status_kind': 'loss',
            'is_loss_warning': True,
            'status_text': 'این پروژه برای ماه جاری در حالت ضررده هست و امکان تایید نشدن تسک وجود دارد.',
            'preinvoice_total': preinvoice_total,
            'expense_total': expense_total,
            'financial_expense_total': financial_expense_total,
            'task_salary_cost_total': task_salary_cost_total,
            'net_amount': net_amount,
        }
    if net_amount == 0:
        return {
            'status_kind': 'neutral',
            'is_loss_warning': False,
            'status_text': 'این پروژه در ماه جاری در حالت خنثی مالی است.',
            'preinvoice_total': preinvoice_total,
            'expense_total': expense_total,
            'financial_expense_total': financial_expense_total,
            'task_salary_cost_total': task_salary_cost_total,
            'net_amount': net_amount,
        }
    return {
        'status_kind': 'profit',
        'is_loss_warning': False,
        'status_text': 'این پروژه در ماه جاری در حالت سودده است.',
        'preinvoice_total': preinvoice_total,
        'expense_total': expense_total,
        'financial_expense_total': financial_expense_total,
        'task_salary_cost_total': task_salary_cost_total,
        'net_amount': net_amount,
    }


def work_tasks_queryset_for_list_query_string(user, query_string):
    """
    Same queryset as WorkTaskView for a GET query string (without leading '?').
    Used after inline deadline updates to see if the task still matches list filters.
    """
    path = '/work/tasks/'
    if query_string:
        req = _task_list_rf.get(f'{path}?{query_string.lstrip("?")}')
    else:
        req = _task_list_rf.get(path)
    req.user = user
    view = WorkTaskView()
    view.request = req
    return view.get_queryset()


class WorkProjectMetaAjaxView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        project_id = request.GET.get('project_id')
        if not project_id or not str(project_id).isdigit():
            return JsonResponse({'message': 'project_id نامعتبر است.'}, status=400)

        available_projects = _get_task_context_projects(request.user)
        project = get_object_or_404(available_projects, pk=int(project_id))
        project_members = project.get_members()
        users_html = render_to_string(
            "sdo/dropdown_list_options/invited_users.html",
            {"all_users": project_members}
        )
        financial_status = _get_project_financial_status(project.id)
        return JsonResponse({
            "users": users_html,
            "project_is_loss_warning": financial_status['is_loss_warning'],
            "project_financial_status_text": financial_status['status_text'],
            "project_financial_status_kind": financial_status['status_kind'],
            "project_preinvoice_total": financial_status['preinvoice_total'],
            "project_expense_total": financial_status['expense_total'],
            "project_financial_expense_total": financial_status['financial_expense_total'],
            "project_task_salary_cost_total": financial_status['task_salary_cost_total'],
            "project_net_amount": financial_status['net_amount'],
        })



class WorkDayView(generic.View):
    model = WorkDay
    template_name = 'work/days.html'

    def get(self, request, *args, **kwargs):
        user = self.request.user
        context = {}
        context["months"] = months
        context["days"] = days

        selected_user_id = request.GET.get('selected_user_id', None)
        if selected_user_id and user.is_superuser:
            selected_user = get_object_or_404(User, id=selected_user_id)
        else:
            selected_user = user

        qs = self.model.objects.filter(user=selected_user)
        today_jalali = basejdatetime.datetime.today().date()
        current_year = today_jalali.year
        current_month = today_jalali.month
        first_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1)
        first_of_the_month = first_of_the_month.togregorian()
        last_day_of_the_month = 31
        last_of_the_month = None

        check = True
        while check:
            try:
                last_of_the_month = basejdatetime.date(current_year, current_month, last_day_of_the_month).togregorian()
            except ValueError:
                last_day_of_the_month -= 1
            else:
                check = False

        jalali_month_number = self.request.GET.get('month_number', None)

        if jalali_month_number:
            current_month = int(jalali_month_number)
            print(basejdatetime.date(year=current_year, month=current_month, day=1))
            first_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1).togregorian()
            check = True
            while check:
                try:
                    last_of_the_month = basejdatetime.date(current_year, current_month, last_day_of_the_month).togregorian()
                except ValueError:
                    last_day_of_the_month -= 1
                else:
                    check = False
        qs = qs.filter(date__range=[first_of_the_month, last_of_the_month])

        context['current_month_name'] = months[current_month]
        context['current_month_number'] = str(current_month)
        context['current_year'] = current_year
        context["all_work_times"] = range(0, 11)
        context["days"] = days
        context['all_users'] = User.objects.filter(is_active=True, org=user.org)

        if qs:
            work_days_list = []
            first_obj_weekday = qs.first().date.weekday()
            range_number = None
            if first_obj_weekday == 0:
                range_number = 2
            
            elif first_obj_weekday == 1:
                range_number = 3

            elif first_obj_weekday == 2:
                range_number = 4

            elif first_obj_weekday == 3:
                range_number = 5

            elif first_obj_weekday == 4:
                range_number = 6

            elif first_obj_weekday == 5:
                range_number = 0

            elif first_obj_weekday == 6:
                range_number = 1


            for i in range(range_number):
                work_days_list.append(None) 
            
            for obj in qs:
                work_days_list.append(obj)
            context["work_days"] = work_days_list
        return render(request, self.template_name, context)
    
    def post(self, request, *args, **kwargs):
        today = datetime.today().date()
        user = self.request.user

        # Determine the selected user
        selected_user_id = self.request.POST.get('selected_user_id', None)
        print("selected_user_id: ", selected_user_id)
        if selected_user_id and user.is_superuser:
            selected_user = get_object_or_404(User, id=selected_user_id)
        else:
            selected_user = user

        # Fetch form data
        day_number = self.request.POST.get('day_number', None)
        work_time = self.request.POST.get('work_time', None)
        from_date = self.request.POST.get('from_date', None)
        to_date = self.request.POST.get('to_date', None)

        # Validate and process date range
        if from_date and to_date and work_time is not None:
            if not work_time.isdigit():
                return HttpResponse('ساعت کاری نامعتبر - ساعت کاری از جنس عدد مثبت معتبر می‌باشد.')
            
            # Convert `from_date` to Gregorian
            from_date = from_date.split('/')
            from_date = basejdatetime.date(
                int(from_date[0]), int(from_date[1]), int(from_date[2])
            ).togregorian()

            # Convert `to_date` to Gregorian
            to_date = to_date.split('/')
            to_date = basejdatetime.date(
                int(to_date[0]), int(to_date[1]), int(to_date[2])
            ).togregorian()

            if from_date < today:
                return HttpResponse('تاریخ نامعتبر - امروز به بعد معتبر می‌باشد.')

            # Filter by the selected day within the range
            if day_number and day_number.isdigit():
                day_number = int(day_number)
                WorkDay.objects.filter(
                    user=selected_user,
                    date__range=[from_date, to_date],
                    date__iso_week_day=day_number
                ).update(work_time=abs(int(work_time)))
            else:
                # Update all days in the range if no specific day is selected
                WorkDay.objects.filter(
                    user=selected_user,
                    date__range=[from_date, to_date]
                ).update(work_time=abs(int(work_time)))

            messages.success(self.request, "تغییرات با موفقیت اعمال شد")
            redirect_url = reverse('work:work-days')
            if selected_user_id:
                redirect_url += f"?selected_user_id={selected_user_id}"
            return redirect(redirect_url)


        # Validate and process single day update
        if day_number and work_time is not None:
            if not work_time.isdigit():
                return HttpResponse('ساعت کاری نامعتبر - ساعت کاری از جنس عدد مثبت باید باشد.')
            
            if not day_number.isdigit():
                return HttpResponse('روز نامعتبر - عدد روز از جنس عدد مثبت باید باشد.')
            
            WorkDay.objects.filter(
                user=selected_user,
                date__gte=today,
                date__iso_week_day=int(day_number)
            ).update(work_time=abs(int(work_time)))

            messages.success(self.request, "تغییرات با موفقیت اعمال شد")
            redirect_url = reverse('work:work-days')
            if selected_user_id:
                redirect_url += f"?selected_user_id={selected_user_id}"
            return redirect(redirect_url)


        return redirect('work:work-days')


class WorkTaskView(LoginRequiredMixin, generic.ListView):
    model = WorkTask
    template_name = 'work/tasks.html'
    context_object_name = 'tasks'
    paginate_by = 10

    def get(self, request, **kwargs):
        self.object_list = self.get_queryset()

        # Redirect to last valid page if requested page is out of range
        page_param = request.GET.get('page', None)
        if page_param is not None:
            paginator = Paginator(self.object_list, self.paginate_by)

            # If there are no pages, drop the page parameter
            if paginator.num_pages == 0:
                params = request.GET.copy()
                params.pop('page', None)
                url = request.path
                if params:
                    url = f"{url}?{params.urlencode()}"
                return HttpResponseRedirect(url)

            # Normalize invalid values and redirect if needed
            try:
                requested_page = int(page_param)
            except (TypeError, ValueError):
                requested_page = 1

            if requested_page < 1:
                requested_page = 1

            if requested_page > paginator.num_pages:
                params = request.GET.copy()
                params['page'] = paginator.num_pages
                return HttpResponseRedirect(f"{request.path}?{params.urlencode()}")

        context = self.get_context_data()
        return self.render_to_response(context)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["project_loss_warning_ids"] = []
        base_qs = self.object_list
        user = self.request.user
        user_org = user.org
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        url_params = self.request.GET.dict()
        context['url_params'] = url_params
        context["default_deadline_from"] = today
        context["default_deadline_to"] = today
        if user_org:
            all_projects = _get_task_context_projects(user)
            context["all_projects"] = all_projects
            project_loss_warning_ids = _get_project_loss_warning_ids(
                list(all_projects.values_list('id', flat=True))
            )
            context["project_loss_warning_ids"] = list(project_loss_warning_ids)
            users = User.objects.filter(org=user_org)
            project_filter_id = self.request.GET.get('project', None)
            if project_filter_id:
                project = get_object_or_404(Project, pk=int(project_filter_id))
                users = users
                users = project.get_members()
            context["all_users"] = users
            int_list = list(range(0,11))
            float_list = [x + 0.5 for x in int_list]
            total_list = int_list + float_list
            context["all_priorities"] = sorted(total_list[:-1])
            context['all_labels'] = Label.objects.filter(org=user_org)
            # Add status choices for filter
            from .models import WorkTask
            context["status_choices"] = WorkTask.STATUS_CHOICES
            context["pm_status_choices"] = WorkTask.PM_STATUS_CHOICES
            context["admin_status_choices"] = WorkTask.ADMIN_STATUS_CHOICES
            context["awaiting_approval_me_count"] = base_qs.\
                select_related('awaiting_approval_user').\
                    filter(awaiting_approval_user=user, status='done').count()
            
            context["total_awaiting_approval_me_count"] = WorkTask.objects.filter(
                awaiting_approval_user=user,
                status='done',
                pm_status='open'
            ).exclude(status='deleted').count()
            
            if user.is_main_manager:
                print("user.is_main_manager")
                context["admin_waiting_approval_count"] = WorkTask.objects.filter(assigned_to__org=user.org, pm_status='approved', admin_status='open').count()

            context["my_tasks_count"] = base_qs.filter(assigned_to=user).count()
            context["my_project_tasks_count"] = base_qs.filter(project_manager=user).count()
            context["objects_count"] = base_qs.count()
            context["added_tasks_count"] = base_qs.filter(assigned_to=user, status='added').count()
            context["deleted_tasks_count"] = base_qs.filter(assigned_to=user, status='deleted').count()
            context["interval_tasks_count"] = base_qs.filter(assigned_to=user, status='interval_period').count()
            context["past_date_tasks_count"] = WorkTask.objects.filter(assigned_to=user, status='past_date').count()
            context["yestreday_tasks_count"] = WorkTask.objects.\
                filter(deadline=yesterday, assigned_to=user).count()
            context["today_tasks_count"] = WorkTask.objects.\
                filter(deadline=today, assigned_to=user).count()
            context["tomorrow_tasks_count"] = WorkTask.objects.\
                filter(deadline=tomorrow, assigned_to=user).count()
            context["none_date_tasks_count"] = base_qs.filter(deadline__isnull=True).count()
            context["task_to_others_count"] = base_qs.\
                filter(Q(created_by=user) &  ~Q(assigned_to=user)).count()
            
            
            context["approved_pm_tasks_count"] = base_qs.filter(pm_status='approved').count()
            context["open_pm_count"] = base_qs.filter(
                status='done',
                admin_status='open',
                pm_status='open'
            ).count()
            
            tasks = context.get('tasks', [])
            task_project_ids = sorted({
                getattr(task, 'project_id', None)
                for task in tasks
                if getattr(task, 'project_id', None)
            })
            project_status_map = {
                project_id: _get_project_financial_status(project_id)
                for project_id in task_project_ids
            }
            for task in tasks:
                task_project_id = getattr(task, 'project_id', None)
                task_status = project_status_map.get(task_project_id, {})
                status_kind = task_status.get('status_kind')
                task.project_financial_status_kind = status_kind
                if status_kind == 'loss':
                    task.project_financial_status_short = 'در ضرر'
                elif status_kind == 'profit':
                    task.project_financial_status_short = 'در سود'
                elif status_kind == 'neutral':
                    task.project_financial_status_short = 'خنثی'
                else:
                    task.project_financial_status_short = ''
                task.project_is_negative = status_kind == 'loss'

            context["negative_projects"] = list(project_loss_warning_ids)
            context["project_status"] = project_status_map
            
        return context
    
    def get_queryset(self):
        user = self.request.user
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        today = datetime.now().date()
        my_project_tasks = self.request.GET.get('my_project_tasks', None)
        
        # For main managers, we need to see all tasks in their organization
        # For regular users, we restrict to their tasks/projects
        if user.is_main_manager:
            print("user.is_main_manager")
            qs = super().get_queryset().filter(assigned_to__org=user.org).select_related('project', 'assigned_to', 'created_by').\
                prefetch_related('labels')
        else:
            print("user.is_not_main_manager")
            base_qs = super().get_queryset()
            if my_project_tasks:
                # For "my projects" we must show all tasks in projects managed/owned by the user.
                qs = base_qs.filter(Q(project__created_by=user) | Q(project_manager=user))
            else:
                qs = base_qs.filter(assigned_to__org=user.org).filter(
                    Q(project__created_by=user) | Q(project_manager=user) | Q(assigned_to=user) | Q(created_by=user)
                )
            qs = qs.select_related('project', 'assigned_to', 'created_by').prefetch_related('labels')
        

        url_params = self.request.GET.dict()    
        
        project = self.request.GET.get('project', None)
        search = self.request.GET.get('search', None)

        is_approved = self.request.GET.get('is_approved', None)
        is_rejected = self.request.GET.get('is_rejected', None)
        approval_pending = self.request.GET.get('approval_pending', None)
        approval_pending_admin = self.request.GET.get('approval_pending_admin', None)
        my_tasks = self.request.GET.get('my_tasks', None)
        my_project_tasks = self.request.GET.get('my_project_tasks', None)
        task_to_others = self.request.GET.get('task_to_others', None)
        awaiting_approval_me = self.request.GET.get('awaiting_approval_me', None)
        added_tasks = self.request.GET.get('added_tasks', None)
        past_date_tasks = self.request.GET.get('past_date_tasks', None)
        deleted_tasks = self.request.GET.get('deleted_tasks', None)
        yesterday_tasks = self.request.GET.get('yestreday_tasks', None)
        today_tasks = self.request.GET.get('today_tasks', None)
        done_today = self.request.GET.get('done_today', None)
        tomorrow_tasks = self.request.GET.get('tomorrow_tasks', None)
        deadline_from = self.request.GET.get('deadline_from', None)
        deadline_to = self.request.GET.get('deadline_to', None)
        none_date = self.request.GET.get('none_date', None)
        all_tasks = self.request.GET.get('all_tasks', None)
        all_dates = self.request.GET.get('all_dates', None)
        assigned_to = self.request.GET.get('assigned_to', None)
        
        # New filters for task attributes
        status_filter = self.request.GET.get('status', None)
        priority_filter = self.request.GET.get('priority', None)
        label_filter = self.request.GET.get('label', None)
        pm_status_filter = self.request.GET.get('pm_status', None)
        admin_status_filter = self.request.GET.get('admin_status', None)

        id_search = False

        if search:
            print("search: ", search)
            if 'id-' in search:
                id_search = True
                id = search.split('id-')[1]
                if id.isdigit():
                    qs = qs.filter(id=id)
            elif search.isdigit():
                qs = qs.filter(Q(title__icontains=search) | Q(pk=search)).distinct()
            else:
                qs = qs.filter(Q(title__icontains=search))

        if project:
            print("project: ", project)
            qs = qs.filter(project__id=int(project))
        
        if assigned_to:
            print("assigned_to: ", assigned_to)
            qs = qs.filter(assigned_to__id=int(assigned_to))
        
        # New attribute filters
        if status_filter:
            print("status_filter: ", status_filter)
            qs = qs.filter(status=status_filter)
        
        if priority_filter:
            print("priority_filter: ", priority_filter)
            try:
                priority_value = float(priority_filter)
                qs = qs.filter(priority=priority_value)
            except ValueError:
                pass
        
        if label_filter:
            print("label_filter: ", label_filter)
            try:
                qs = qs.filter(labels__id=int(label_filter))
            except ValueError:
                pass
        
        if pm_status_filter:
            print("pm_status_filter: ", pm_status_filter)
            qs = qs.filter(pm_status=pm_status_filter)
        
        if admin_status_filter:
            print("admin_status_filter: ", admin_status_filter)
            qs = qs.filter(admin_status=admin_status_filter)
        
        if is_approved:
            print("is_approved: ", is_approved)
            qs = qs.filter(pm_status='approved')
        
        if is_rejected:
            print("is_rejected: ", is_rejected)
            qs = qs.filter(Q(pm_status='rejected') | Q(admin_status='rejected'))

        if approval_pending:
            print("approval_pending: ", approval_pending)
            qs = qs.filter(status='done', admin_status='open', pm_status='open')
        
        if approval_pending_admin:
            print("approval_pending_admin: ", approval_pending_admin)
            qs = qs.filter(status='done', admin_status='open', pm_status='approved')

        
        if awaiting_approval_me:
            print("awaiting_approval_me: ", awaiting_approval_me)
            # Keep this filter aligned with the notice counter and dashboard card.
            qs = qs.filter(
                awaiting_approval_user=user,
                status='done',
                pm_status='open'
            ).exclude(status='deleted')
        else:
            print("no awaiting_approval_me")

        if my_tasks:
            print("my_tasks: ", my_tasks)
            qs = qs.filter(assigned_to=user)
        
        if my_project_tasks:
            print("my_project_tasks: ", my_project_tasks)
            qs = qs.filter(Q(project__created_by=user) | Q(project_manager=user))
        
        if task_to_others:
            print("task_to_others: ", task_to_others)
            qs = qs.filter(created_by=user).exclude(assigned_to=user)

        if added_tasks:
            print("added_tasks: ", added_tasks)
            qs = qs.filter(status='added')

        if past_date_tasks:
            print("past_date_tasks: ", past_date_tasks)
            qs = qs.filter(status='past_date')   
        
        if deleted_tasks:
            print("deleted_tasks: ", deleted_tasks)
            qs = qs.filter(status='deleted')

        if done_today:
            print("done_today: ", done_today)
            qs = qs.filter(status='done', done_at__date=today)
            if not user.is_main_manager:
                qs = qs.filter(
                    Q(assigned_to=user) | Q(project__created_by=user) | Q(project_manager=user) | Q(created_by=user)
                )
        elif all_dates:
            print("all_dates: ", all_dates)
            if not user.is_main_manager and not my_project_tasks:
                qs = qs.filter(Q(assigned_to=user) | Q(project__created_by=user) | Q(project_manager=user))
        elif today_tasks:
            print("today_tasks: ", today_tasks)
            qs = qs.filter(deadline=today)
            if not user.is_main_manager:
                qs = qs.filter(
                    Q(assigned_to=user) | Q(project__created_by=user) | Q(project_manager=user) | Q(created_by=user)
                )
        elif yesterday_tasks:
            print("yesterday_tasks: ", yesterday_tasks)
            qs = qs.filter(deadline=yesterday)
            if not user.is_main_manager:
                qs = qs.filter(
                    Q(assigned_to=user) | Q(project__created_by=user) | Q(project_manager=user) | Q(created_by=user)
                )
        elif tomorrow_tasks:
            print("tomorrow_tasks: ", tomorrow_tasks)
            qs = qs.filter(deadline=tomorrow)
            if not user.is_main_manager:
                qs = qs.filter(
                    Q(assigned_to=user) | Q(project__created_by=user) | Q(project_manager=user) | Q(created_by=user)
                )
        elif deadline_from or deadline_to:
            print("deadline_from or deadline_to: ", deadline_from, deadline_to)
            if deadline_from and not all_dates and not id_search:
                deadline_from = deadline_from.split('/')
                year = int(deadline_from[0])
                month = int(deadline_from[1])
                day = int(deadline_from[2])
                deadline_from = basejdatetime.date(year, month, day).togregorian()
                qs = qs.filter(Q(deadline__gte=deadline_from))

            if deadline_to and not all_dates and not id_search:
                print("deadline_to: ", deadline_to)
                deadline_to = deadline_to.split('/')
                year = int(deadline_to[0])
                month = int(deadline_to[1])
                day = int(deadline_to[2])
                deadline_to = basejdatetime.date(year, month, day).togregorian()
                qs = qs.filter(Q(deadline__lte=deadline_to))
        
        # Simple solution: if no specific filters are applied, show today's tasks for the user
        # This must be done BEFORE ordering
        order_by_field = self.request.GET.get('order_by', None)
        has_any_filter = any([
            search, project, assigned_to, is_approved, is_rejected, 
            approval_pending, approval_pending_admin, my_tasks, 
            my_project_tasks, task_to_others, awaiting_approval_me, 
            added_tasks, past_date_tasks, deleted_tasks, 
            yesterday_tasks, today_tasks, done_today, tomorrow_tasks, 
            deadline_from, deadline_to, none_date, all_tasks, all_dates,
            status_filter, priority_filter, label_filter, pm_status_filter, admin_status_filter
        ])
        
        if not has_any_filter:
            print("no specific filters are applied, show today's tasks for the user")
            qs = qs.filter(deadline=today, assigned_to=user)
        
        # Ordering logic - MUST be applied AFTER all filters
        order_direction = self.request.GET.get('order_direction', 'asc')
        
        # Valid fields for ordering
        valid_order_fields = [
            'deadline', 'priority', 'created_at', 'updated_at', 
            'title', 'status', 'pm_status', 'admin_status', 'done_at',
            'id'
        ]
        
        if order_by_field and order_by_field in valid_order_fields:
            if order_direction == 'desc':
                order_by_field = '-' + order_by_field
            qs = qs.order_by(order_by_field)
        else:
            # Default ordering - only if no custom ordering is specified
            qs = qs.order_by('deadline')
            
        return qs


class WorkTaskAddView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = WorkTask
    fields = ('title', 'project', 'assigned_to', 'priority', 'labels', 'description', 'deadline_time', 'repeat_type')
    template_name = 'work/tasks.html'
    success_message = 'کار جدید ثبت شد'

    def get_context_data(self, **kwargs) -> dict[str]:
        context = super().get_context_data(**kwargs)
        context["project_loss_warning_ids"] = []
        user = self.request.user
        user_org = user.org
        if user_org:
            all_projects = _get_task_context_projects(user)
            context["all_projects"] = all_projects
            context["project_loss_warning_ids"] = list(
                _get_project_loss_warning_ids(list(all_projects.values_list('id', flat=True)))
            )
            users = User.objects.filter(org=user_org)
            project_filter_id = self.request.GET.get('project', None)
            if project_filter_id:
                project = get_object_or_404(Project, pk=int(project_filter_id))
                users = users
                users = project.get_members()
            context["all_users"] = users
            int_list = list(range(0,11))
            float_list = [x + 0.5 for x in int_list]
            total_list = int_list + float_list
            context["all_priorities"] = sorted(total_list[:-1])
            context['all_labels'] = Label.objects.filter(org=user_org)
            
        return context

    def get_success_url(self) -> str:
        if 'add' in self.request.META.get('HTTP_REFERER'):
            return reverse_lazy('work:tasks')
        return self.request.META.get('HTTP_REFERER')

    def form_valid(self, form: BaseModelForm) -> HttpResponse:
        instance = form.instance
        user = self.request.user
        instance.created_by = user
        
        # Extracting data from form
        assigned_to = form.cleaned_data.get('assigned_to', None)
        priority = form.cleaned_data.get('priority', 0)
        deadline = self.request.POST.get('deadline', None)
        repeat_until = self.request.POST.get('repeat_until', None)
        repeat_days_of_week = self.request.POST.getlist('repeat_days_of_week', None)
        today = datetime.today().date()
        labels = form.cleaned_data.get('labels')
        title = self.request.POST.get('title', None)
        description = self.request.POST.get('description', None)

        if assigned_to == user or assigned_to == None:
            if not description:
                form.add_error('', 'توضیحات نمیتواند خالی باشد!')
                return super().form_invalid(form)
            elif title == description:
                form.add_error('', 'عنوان و توضیحات نمیتوانند یکسان باشند!')
                return super().form_invalid(form)
            else:
                instance.description = description

            
        if assigned_to != user and assigned_to is not None:
            if not description:
                form.add_error('', 'توضیحات نمیتواند خالی باشد!')
                return super().form_invalid(form)
            elif title == description:
                form.add_error('', 'عنوان و توضیحات نمیتوانند یکسان باشند!')
                return super().form_invalid(form)
            else:
                instance.description = description


        if assigned_to == None:
            assigned_to = user
        
        # Update the instance's assigned_to field
        instance.assigned_to = assigned_to
        
        # Handling deadlines
        # if deadline:
        #     deadline = self.parse_date(deadline)
        #     if deadline < today and not user.is_super_admin:
        #         form.add_error('', 'تاریخ ددلاین نمیتواند برای دیروز و قبل‌تر باشد!')
        #         return super().form_invalid(form)
        #     else:
        #         instance.deadline = deadline

        deadline = self.parse_date(deadline)
        instance.deadline = deadline

        # Handling repeat_until
        if repeat_until:
            repeat_until = self.parse_date(repeat_until)
            if repeat_until <= today:
                form.add_error('', 'تاریخ پایان تکرار نمیتواند برای امروز و قبل‌تر باشد!')
                return super().form_invalid(form)
            else:
                instance.repeat_until = repeat_until

        # Handling repeat_days_of_week
        if repeat_days_of_week:
            instance.repeat_days_of_week = repeat_days_of_week

        # Validations for assigning tasks
        if assigned_to != user and not deadline:
            form.add_error('', 'تاریخ ددلاین ثبت نشده است!')
            return super().form_invalid(form)
        
        if assigned_to != user:
            if priority <= 0:
                form.add_error('', 'تعریف کار برای همکاران نمیتواند صفر ساعت باشد!')
                return super().form_invalid(form)

            assigned_user_priority = self.get_assigned_user_priority(assigned_to, deadline)
            user_work_time = self.get_user_work_time(assigned_to, deadline)
            assigned_user_free_time = user_work_time - assigned_user_priority
            if assigned_user_free_time <= 0 and not repeat_until:
                form.add_error('', 'همکار موردنظر در این روز خودش کلی کار داره!')
                return super().form_invalid(form)

        # Save the main task instance
        instance.save()
        # send sms
        self.send_sms_to_user(task=instance)
        instance.labels.set(labels)

        if repeat_until:
            # Create repeated tasks based on the repeat_type
            self.create_repeated_tasks(instance, user)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return _task_modal_ajax_ok(str(self.success_message), instance.pk)

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return _task_modal_ajax_errors(form)
        return super().form_invalid(form)

    def send_sms_to_user(self, task):
        if task.created_by != task.assigned_to:
            if task.assigned_to.valid_phone:
                data = {
                        "receptor": task.assigned_to.phone,
                        "token": task.created_by.first_name.replace(" ", "-"),
                        "token2": task.get_absolute_url(),
                        "token3": task.project.title.replace(" ", "-"),
                        "template": 'sdo-new-subtask'
                }
                result = send_sms(data, 'new_subtask', task.assigned_to)
                today = datetime.now()
                if task.assigned_to.email_alerts:
                    email_data = {
                        "user": task.assigned_to,
                        "task": WorkTask.objects.get(pk=task.pk),
                        "domain": 'sdo.ir',
                        "today": datetime2jalali(today).strftime('%H:%M - %Y/%m/%d')
                    }
                    email_message = get_template('work/assignment_notif_email_txt.html').render(email_data)
                    try:
                        msg = EmailMessage(
                            f"کار جدید در اس دو",
                            email_message,
                            'Sdo <info@sdo.ir>',
                            [task.assigned_to.email]
                        )
                        msg.content_subtype = "html"
                        msg.send()
                    except Exception as e:
                        print(e)

    def parse_date(self, date_str: str) -> datetime:
        """Parses a date string in 'YYYY/MM/DD' format to a datetime object."""
        year, month, day = map(int, date_str.split('/'))
        return basejdatetime.date(year, month, day).togregorian()

    def get_assigned_user_priority(self, assigned_to, deadline):
        """Gets the total priority assigned to a user for a given deadline."""
        return WorkTask.objects.exclude(Q(deadline__isnull=True) | Q(status='deleted'))\
            .filter(assigned_to=assigned_to, deadline=deadline)\
            .aggregate(Sum('priority'))['priority__sum'] or 0

    def get_user_work_time(self, assigned_to, deadline):
        """Fetches the work time for a user on a given deadline."""
        work_day = WorkDay.objects.filter(user=assigned_to, date=deadline)
        return work_day.first().work_time if work_day.exists() else 8  # Default to 8 hours if no record exists

    def create_repeated_tasks(self, instance, user):
        """Creates tasks based on the repetition rules."""
        repeat_until_date = instance.repeat_until

        # Check if instance.deadline is a valid date or datetime
        if isinstance(instance.deadline, datetime):
            current_date = instance.deadline
        elif isinstance(instance.deadline, date):
            # Convert date to datetime at midnight
            current_date = datetime.combine(instance.deadline, datetime.min.time())
        else:
            raise ValueError("Invalid deadline: must be a datetime or date object.")

        # Ensure repeat_until_date is also a datetime object
        if isinstance(repeat_until_date, date):
            repeat_until_date = datetime.combine(repeat_until_date, datetime.min.time())

        if instance.repeat_type == 'daily':
            current_date = current_date.date()            
            current_date += timedelta(days=1) # skip duplicate first day
            
            while current_date <= repeat_until_date.date():
                assigned_user_priority = self.get_assigned_user_priority(instance.assigned_to, current_date)
                user_work_time = self.get_user_work_time(instance.assigned_to, current_date)
                assigned_user_free_time = user_work_time - assigned_user_priority
                jalali_current_date = jdatetime.date.fromgregorian(date=current_date)

                if assigned_user_free_time > 0:
                    task = WorkTask.objects.create(
                        title=instance.title,
                        project=instance.project,
                        assigned_to=instance.assigned_to,
                        priority=instance.priority,
                        description=instance.description,
                        deadline=current_date,
                        repeat_type=instance.repeat_type,
                        repeat_until=instance.repeat_until,
                        created_by=user,
                    )
                    task.labels.set(instance.labels.all())
                    # self.send_sms_to_user(task=task)
                    formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                    messages.success(self.request, message=f'تسک برای روز {formatted_date} ایجاد شد.')
                else:
                    formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                    messages.warning(self.request, message=f'تسک برای روز {formatted_date} به علت عدم وجود ساعت آزاد ایجاد نشد.')

                current_date += timedelta(days=1)


        elif instance.repeat_type == 'weekly' and instance.repeat_days_of_week:
            day_map = {
                'saturday': 0,   
                'sunday': 1,     
                'monday': 2,     
                'tuesday': 3,    
                'wednesday': 4,  
                'thursday': 5,   
                'friday': 6     
            }

            jalali_current_date = jdatetime.date.fromgregorian(date=current_date)
            jalali_repeat_until_date = jdatetime.date.fromgregorian(date=repeat_until_date)
            days_of_week = [day_map[day] for day in instance.repeat_days_of_week if day in day_map]

            # Advance to the next available selected weekday if current date is today
            while jalali_current_date.weekday() not in days_of_week and jalali_current_date <= jalali_repeat_until_date:
                jalali_current_date += timedelta(days=1)

            # Loop through the dates and create tasks on the selected Jalali weekdays
            while jalali_current_date <= jalali_repeat_until_date:
                if jalali_current_date.weekday() in days_of_week:
                    gregorian_deadline = jalali_current_date.togregorian()

                    # Skip task creation for today if it matches the original deadline
                    if gregorian_deadline != instance.deadline:
                        assigned_user_priority = self.get_assigned_user_priority(instance.assigned_to, gregorian_deadline)
                        user_work_time = self.get_user_work_time(instance.assigned_to, gregorian_deadline)
                        assigned_user_free_time = user_work_time - assigned_user_priority
                        if assigned_user_free_time > 0:
                            task = WorkTask.objects.create(
                                title=instance.title,
                                project=instance.project,
                                assigned_to=instance.assigned_to,
                                priority=instance.priority,
                                description=instance.description,
                                deadline=gregorian_deadline, 
                                repeat_type=instance.repeat_type,
                                repeat_until=instance.repeat_until,
                                created_by=user,
                            )
                            task.labels.set(instance.labels.all())
                            # self.send_sms_to_user(task=task)
                            formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                            messages.success(self.request, message=f'تسک برای روز {formatted_date} ایجاد شد.')
                        else:
                            formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                            messages.warning(self.request, message=f'تسک برای روز {formatted_date} به علت عدم وجود ساعت آزاد ایجاد نشد.')

                # Increment the Jalali date by one week to move to the next occurrence
                jalali_current_date += timedelta(days=1)


        elif instance.repeat_type == 'monthly':
            jalali_current_date = jdatetime.date.fromgregorian(date=current_date.date())
            jalali_repeat_until_date = jdatetime.date.fromgregorian(date=repeat_until_date.date())

            # Skip the first day if it's already the deadline (prevent duplicate tasks)
            if jalali_current_date == jdatetime.date.fromgregorian(date=instance.deadline):
                jalali_current_date = jalali_current_date.replace(month=jalali_current_date.month + 1)

            while jalali_current_date <= jalali_repeat_until_date:
                gregorian_deadline = jalali_current_date.togregorian()
                assigned_user_priority = self.get_assigned_user_priority(instance.assigned_to, gregorian_deadline)
                user_work_time = self.get_user_work_time(instance.assigned_to, gregorian_deadline)
                assigned_user_free_time = user_work_time - assigned_user_priority
                if assigned_user_free_time > 0:
                    task = WorkTask.objects.create(
                        title=instance.title,
                        project=instance.project,
                        assigned_to=instance.assigned_to,
                        priority=instance.priority,
                        description=instance.description,
                        deadline=gregorian_deadline,
                        repeat_type=instance.repeat_type,
                        repeat_until=instance.repeat_until,
                        created_by=user,
                    )
                    task.labels.set(instance.labels.all())
                    # self.send_sms_to_user(task=task)
                    formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                    messages.success(self.request, message=f'تسک برای روز {formatted_date} ایجاد شد.')
                else:
                    formatted_date = str(jalali_current_date.strftime("%d-%m-%Y"))
                    messages.warning(self.request, message=f'تسک برای روز {formatted_date} به علت عدم وجود ساعت آزاد ایجاد نشد.')

                # Increment the Jalali date by one month using the replace method
                if jalali_current_date.month == 12:
                    # Move to the next year if it's December
                    jalali_current_date = jalali_current_date.replace(year=jalali_current_date.year + 1, month=1)
                else:
                    # Increment the month normally
                    jalali_current_date = jalali_current_date.replace(month=jalali_current_date.month + 1)


class WorkTaskUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = WorkTask
    fields = ('priority', 'labels', 'description', 'deadline_time', 'project_manager', 'awaiting_approval_user', )
    template_name = 'work/tasks.html'
    success_message = 'کار ویرایش شد'
    
    def get_success_url(self) -> str:
        return self.request.META.get('HTTP_REFERER')

    def post(self, request, *args, **kwargs):
        # مودال حذف فقط delete_task / title / priority می‌فرستد؛ فرم به‌خاطر description اجباری،
        # پیش از form_valid در is_valid() شکست می‌خورد — حذف را بدون اعتبارسنجی فیلدهای ویرایش انجام بده.
        if request.POST.get('delete_task'):
            self.object = self.get_object()
            return self._dispatch_delete_task(request)
        return super().post(request, *args, **kwargs)

    def _dispatch_delete_task(self, request):
        obj = self.object
        user = request.user
        can_delete = (
            user.is_superuser
            or getattr(user, 'is_super_admin', False)
            or obj.project_manager_id == user.id
        )
        if not can_delete:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'ok': False, 'errors': ['عدم دسترسی به حذف این کار.']}, status=403)
            messages.error(request, 'عدم دسترسی به حذف این کار.')
            redir = self.get_success_url()
            return HttpResponseRedirect(redir) if redir else HttpResponseRedirect(reverse('work:tasks'))

        if user.is_superuser:
            pk_deleted = obj.pk
            obj.delete()
            msg = 'کار از سیستم به‌طور کامل حذف شد.'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse(
                    {'ok': True, 'message': msg, 'task_id': pk_deleted, 'hard_deleted': True}
                )
            messages.success(request, msg)
            redir = self.get_success_url()
            return HttpResponseRedirect(redir) if redir else HttpResponseRedirect(reverse('work:tasks'))

        obj.status = 'deleted'
        obj.save(update_fields=['status'])
        soft_msg = 'کار با وضعیت حذف‌شده ثبت شد.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'ok': True, 'message': soft_msg, 'task_id': obj.pk})
        messages.success(request, soft_msg)
        redir = self.get_success_url()
        return HttpResponseRedirect(redir) if redir else HttpResponseRedirect(reverse('work:tasks'))
    
    def form_valid(self, form):
        title = self.request.POST.get('title', None)
        assigned_to = self.request.POST.get('assigned_to', 0)
        project = self.request.POST.get('project', None)
        priority = form.cleaned_data.get('priority', 0)
        pm_status = self.request.POST.get('pm_status', None)
        description = self.request.POST.get('description', None)
        
        object = self.get_object()
        user = self.request.user
        assigned_to_user = None

        if pm_status:
            form.instance.pm_status = pm_status

        if assigned_to:
            assigned_to_user = User.objects.get(id=assigned_to)
            form.instance.assigned_to = assigned_to_user

        if assigned_to_user != user and assigned_to_user:
            if priority <= 0:
                form.add_error('', 'تعریف کار برای همکاران نمیتواند صفر ساعت باشد!')
                return super().form_invalid(form)
            
            assigned_user_priority = WorkTask.objects.exclude(Q(deadline__isnull=True) | Q(status='deleted')).\
                only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                filter(Q(assigned_to=assigned_to_user) & Q(deadline=object.deadline)).\
                    aggregate(Sum('priority'))['priority__sum']
            if assigned_user_priority is None:
                assigned_user_priority = 0
            user_work_time = 8
            work_day = WorkDay.objects.filter(user=assigned_to_user, date=object.deadline)
            if work_day.exists():
                user_work_time = work_day.first().work_time
            
            assigned_user_free_time =  user_work_time - assigned_user_priority + object.priority
            if assigned_user_free_time <= 0:
                form.add_error('', 'همکار موردنظر در این روز خودش کلی کار داره!')
                return super().form_invalid(form)

        if title:
            form.instance.title = title


        if assigned_to == user or assigned_to == None:
            if not description:
                form.add_error('', 'توضیحات نمیتواند خالی باشد!')
                return super().form_invalid(form)
            elif title == description:
                form.add_error('', 'عنوان و توضیحات نمیتوانند یکسان باشند!')
                return super().form_invalid(form)
            else:
                form.instance.description = description

        if assigned_to != user and assigned_to is not None:
            if not description:
                form.add_error('', 'توضیحات نمیتواند خالی باشد!')
                return super().form_invalid(form)
            elif title == description:
                form.add_error('', 'عنوان و توضیحات نمیتوانند یکسان باشند!')
                return super().form_invalid(form)
            else:
                form.instance.description = description

        if project:
            project = Project.objects.get(id=project)
            form.instance.project = project
            form.instance.project_manager = project.created_by
            form.instance.awaiting_approval_user = project.created_by
            

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            self.object = form.save()
            return _task_modal_ajax_ok(str(self.success_message), self.object.pk)

        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return _task_modal_ajax_errors(form)
        return super().form_invalid(form)



class WorkTaskUpdateAjaxView(LoginRequiredMixin, SuccessMessageMixin, View):
    model = WorkTask

    def post(self, request, pk):
        try:
            user = request.user
            remove_task_in_front = False
            today = datetime.now().date()
            # Retrieve the model instance
            instance = self.model.objects.get(id=pk)

            # Get the field name and value from POST data
            field_name = request.POST.get('field_name')
            field_value = request.POST.get('field_value')
            admin_description = request.POST.get('admin_description', None)

            if admin_description:
                instance.admin_description = admin_description


            if field_name == 'pm_status':
                if user != instance.project_manager:
                    return JsonResponse({'message': 'نیازمند دسترسی مدیرپروژه'}, status=400)

            if field_name == 'admin_status':
                if user.is_main_manager == False:
                    return JsonResponse({'message': 'نیازمند دسترسی مدیر کل'}, status=400)

            # Check permissions for status changes
            if field_name == 'status':
                # Only assigned user, creator, or project manager can change status
                can_change_status = (
                    instance.assigned_to == user or 
                    instance.created_by == user or 
                    (instance.project and instance.project.created_by == user) or
                    user.is_main_manager
                )
                if not can_change_status:
                    return JsonResponse({'message': 'شما اجازه تغییر وضعیت این کار را ندارید'}, status=403)
                
                # If task is already done and approved, prevent changing back to added
                if field_value == 'added' and instance.status == 'done' and instance.pm_status == 'approved':
                    if not user.is_main_manager:
                        return JsonResponse({'message': 'کارهای تایید شده را نمی‌توان به حالت قبلی برگرداند'}, status=400)

            if field_name == 'assigned_to':
                field_value = User.objects.get(Q(pk=field_value))

            if field_name == 'project':
                field_value = Project.objects.get(Q(pk=field_value))

            elif field_name == 'deadline':
                field_value = field_value.split('/')
                year = int(field_value[0])
                month = int(field_value[1])
                day = int(field_value[2])
                new_deadline = basejdatetime.date(year, month, day).togregorian()
                # اگر کاربر سوپر یوزر نیست
                if not user.is_superuser:
                    # اگر ددلاین جدید بعد از ددلاین فعلی بود، اجازه نده
                    if new_deadline > instance.deadline:
                        return JsonResponse({'message': 'شما فقط می‌توانید ددلاین را به تاریخ زودتر تغییر دهید'}, status=400)

                    # اگر تاریخ جدید قبل از امروز بود، هم اجازه نده
                    if new_deadline < today:
                        return JsonResponse({'message': 'عدم امکان ثبت تاریخ برای روزهای گذشته'}, status=400)

                field_value = new_deadline

                if instance.assigned_to != user:
                    if instance.priority <= 0:
                        return JsonResponse({'message': 'تعریف کار برای همکاران نمیتواند صفر ساعت باشد!'}, status=400)

                    assigned_user_priority = WorkTask.objects.exclude(Q(deadline__isnull=True) | Q(status='deleted')).\
                        only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                        filter(Q(assigned_to=instance.assigned_to) & Q(deadline=field_value)).\
                            aggregate(Sum('priority'))['priority__sum']
                    if assigned_user_priority is None:
                        assigned_user_priority = 0
                    user_work_time = 8
                    work_day = WorkDay.objects.filter(user=instance.assigned_to, date=field_value)
                    if work_day.exists():
                        user_work_time = work_day.first().work_time
                    
                    assigned_user_free_time =  user_work_time - assigned_user_priority
                    if assigned_user_free_time <= 0:
                        return JsonResponse({'message': 'همکار موردنظر در این روز خودش کلی کار داره!'}, status=400)
                
                if field_value > today:
                    remove_task_in_front = True
                
                if field_value < today and not user.is_super_admin :
                    return JsonResponse({'message': 'عدم امکان ثبت تاریخ برای روزهای گذشته'}, status=400)

            # Update the specified field
            setattr(instance, field_name, field_value)
            
            # Handle status change to 'done' - set done_at timestamp
            if field_name == 'status' and field_value == 'done':
                if not instance.done_at:
                    from django.utils import timezone
                    instance.done_at = timezone.now()
            elif field_name == 'status' and field_value != 'done':
                # If status is changed from 'done' to something else, clear done_at
                instance.done_at = None

            if field_name in ['pm_status', 'admin_status'] and field_value == 'rejected':
                bale_text = (
                    f"تسک شما رد شد.\n"
                    f"دلیل: {admin_description}\n"
                    f"پروژه: {instance.project.title}\n"
                    f"جزئیات: {instance.get_absolute_url()}"
                )
                send_message_to_bound_user(instance.assigned_to, bale_text)
                
            # Save the changes and verify it was successful
            try:
                instance.save()
                # Refresh from database to ensure we have the latest state
                instance.refresh_from_db()
            except Exception as save_error:
                return JsonResponse({'message': f'خطا در ذخیره تغییرات: {str(save_error)}'}, status=500)

            # Return a success response with updated status
            response_data = {
                'message': 'تغییرات ثبت شد',
                'remove_task_in_front': remove_task_in_front,
                'status': instance.status,
                'is_done': instance.status == 'done',
                'remove_from_list': False,
            }
            if field_name == 'deadline':
                list_query = (request.POST.get('list_query') or '').strip().lstrip('?')
                if not list_query:
                    list_query = urlparse(request.META.get('HTTP_REFERER', '')).query
                try:
                    filtered_qs = work_tasks_queryset_for_list_query_string(user, list_query)
                    response_data['remove_from_list'] = not filtered_qs.filter(pk=instance.pk).exists()
                except Exception:
                    response_data['remove_from_list'] = False

            return JsonResponse(response_data)

        except Exception as e:
            return JsonResponse({'message': str(e)}, status=500)


# ------------------------ Task Attachments (Realtime upload) -----------------------------
class WorkTaskAttachmentCreateAjaxView(LoginRequiredMixin, View):
    def post(self, request, task_id):
        try:
            return self._post_attachment_upload(request, task_id)
        except SuspiciousOperation as exc:
            return JsonResponse(
                {
                    "ok": False,
                    "message": str(exc) or "حجم درخواست یا فایل بیش از حد مجاز است.",
                },
                status=400,
            )

    def _post_attachment_upload(self, request, task_id):
        task = get_object_or_404(WorkTask, pk=task_id)

        user = request.user
        can_upload = (
            user.is_super_admin
            or user.is_main_manager
            or task.created_by == user
            or task.project_manager == user
            or getattr(user, "can_assign_tasks_to_others", False)
        )
        if not can_upload:
            return JsonResponse({"message": "عدم دسترسی"}, status=403)

        description = request.POST.get("description") or request.POST.get("attachment_description") or ""

        files = request.FILES.getlist("file")
        if not files:
            files = request.FILES.getlist("files")

        if not files:
            return JsonResponse({"message": "فایل انتخاب نشده است"}, status=400)

        def _is_image(uploaded):
            ct = getattr(uploaded, "content_type", "") or ""
            return ct.startswith("image/")

        def _format_size(size):
            try:
                size = float(size)
            except Exception:
                return ""
            for unit in ["B", "KB", "MB", "GB", "TB"]:
                if size < 1024:
                    if unit == "B":
                        return f"{int(size)} {unit}"
                    return f"{size:.0f} {unit}"
                size /= 1024
            return f"{size:.0f} TB"

        attachments_payload = []
        for uploaded_file in files:
            attachment = WorkTaskAttachment(
                task=task,
                file=uploaded_file,
                description=description,
                user=user,
            )
            try:
                attachment.full_clean()
                attachment.save()
            except Exception as e:
                return JsonResponse({"message": str(e)}, status=400)

            attachments_payload.append(
                {
                    "id": attachment.pk,
                    "file_url": attachment.file.url if attachment.file else "",
                    "file_name": attachment.get_filename() if hasattr(attachment, "get_filename") else "",
                    "file_size_display": _format_size(getattr(uploaded_file, "size", "")),
                    "description": attachment.description or "",
                    "created_at_display": attachment.get_created_at(),
                    "is_image": _is_image(uploaded_file),
                    "can_delete": (
                        user.is_super_admin
                        or user.is_main_manager
                        or task.created_by == user
                        or task.project_manager == user
                        or attachment.user == user
                    ),
                    "delete_url": reverse(
                        "work:task-attachment-delete-ajax",
                        kwargs={"task_id": task.pk, "attachment_id": attachment.pk},
                    ),
                }
            )

        return JsonResponse(
            {
                "ok": True,
                "attachments": attachments_payload,
                "attachments_count": task.attachments.count(),
            }
        )


class WorkTaskAttachmentDeleteAjaxView(LoginRequiredMixin, View):
    """
    JSON-only responses (no Django HTML 404/403 pages) so fetch().json() always gets a body.
    """

    def post(self, request, task_id, attachment_id):
        try:
            return self._post_delete_attachment(request, task_id, attachment_id)
        except SuspiciousOperation as exc:
            return JsonResponse(
                {"ok": False, "message": str(exc) or "درخواست نامعتبر است."},
                status=400,
            )
        except Exception as exc:
            return JsonResponse(
                {"ok": False, "message": str(exc) or "خطا در حذف پیوست"},
                status=500,
            )

    def _post_delete_attachment(self, request, task_id, attachment_id):
        task = WorkTask.objects.filter(pk=task_id).first()
        if not task:
            return JsonResponse({"ok": False, "message": "کار یافت نشد."}, status=404)

        user = request.user

        attachment = WorkTaskAttachment.objects.filter(pk=attachment_id, task=task).first()
        if not attachment:
            return JsonResponse({"ok": False, "message": "پیوست یافت نشد."}, status=404)

        can_delete = (
            user.is_super_admin
            or user.is_main_manager
            or task.created_by == user
            or task.project_manager == user
            or attachment.user == user
        )
        if not can_delete:
            return JsonResponse({"ok": False, "message": "عدم دسترسی"}, status=403)

        attachment.delete()
        return JsonResponse({"ok": True, "attachments_count": task.attachments.count()})


# ------------------------ Label -----------------------------
class LabelListView(LoginRequiredMixin, ContentCreatorAccessMixin, generic.ListView):
    template_name = 'work/labels/labels.html'
    context_object_name = 'labels'
    model = Label

    paginate_by = None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["object_name_fa"] = 'برچسب'
        context["object_name_fa_plural"] = 'برچسب‌ها'
        context['objects_count'] = self.get_queryset().count()
        if self.request.method != 'POST':
            from django.forms import modelform_factory
            LabelForm = modelform_factory(Label, fields=('title', 'bg_color', 'text_color', 'is_tech'))
            context['form'] = LabelForm()
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        org = self.request.user.org
        qs = qs.filter(org=org)
        search = self.request.GET.get('search', None)
        if search:
            qs = qs.filter(title__icontains=search)
        return qs


class LabelExportExcelView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def get(self, request):
        from io import BytesIO
        import xlsxwriter
        import basejdatetime
        from django.http import HttpResponse

        qs = LabelListView()
        qs.request = request
        qs.args = ()
        qs.kwargs = {}
        labels = qs.get_queryset().select_related('org')

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})

        headers = ['شناسه', 'عنوان', 'سازمان', 'رنگ پس‌زمینه', 'رنگ متن', 'فنی؟', 'تاریخ ایجاد', 'تاریخ ویرایش']
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, label in enumerate(labels, start=1):
            created_at_str = label.created_at.strftime('%Y-%m-%d %H:%M') if label.created_at else ''
            updated_at_str = label.updated_at.strftime('%Y-%m-%d %H:%M') if label.updated_at else ''
            row = [
                label.id,
                label.title or '',
                str(label.org) if getattr(label, 'org', None) else '',
                str(getattr(label, 'bg_color', '') or ''),
                str(getattr(label, 'text_color', '') or ''),
                'بله' if getattr(label, 'is_tech', False) else 'خیر',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="work_labels_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class LabelCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'work/labels/labels.html'
    model = Label
    fields = ('title', 'bg_color', 'text_color', 'is_tech')
    success_message = 'برچسب جدید ایجاد شد'
    success_url = reverse_lazy('work:labels')

    def form_valid(self, form):
        form.instance.org = self.request.user.org
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['labels'] = Label.objects.filter(org=self.request.user.org)
        return context


class LabelUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'work/labels/labels.html'
    model = Label
    fields = ('title', 'bg_color', 'text_color', 'is_tech')
    success_message = 'برچسب به‌روزرسانی شد'
    success_url = reverse_lazy('work:labels')

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(org=self.request.user.org)

    def form_valid(self, form):
        form.instance.org = self.request.user.org
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['labels'] = Label.objects.filter(org=self.request.user.org)
        return context



class LabelDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.DeleteView):
    template_name = 'work/labels/labels.html'
    model = Label
    success_message = 'برچسب حذف گردید'
    success_url = reverse_lazy('work:labels')

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(org=self.request.user.org)
