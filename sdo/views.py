from django.shortcuts import get_object_or_404, render
from .models import *
from main.models import *
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import generic, View
from django.contrib import messages
from accounts.mixins import *
from .mixins import *
from .utils import convert_to_gregorian
from django.db.models import Q, Sum
from datetime import datetime, timedelta
from django.http import HttpResponseNotFound, JsonResponse
from django.template.loader import render_to_string
import jdatetime
from main.utils import send_sms
from django.utils import timezone
from accounts.models import UserCoinHistory
from finance.models import FinancialEntry, PreInvoice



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


def _is_project_in_loss_current_month(project_id):
    if not project_id:
        return False

    month_start, month_end = _current_jalali_month_range()
    preinvoice_qs = PreInvoice.objects.filter(
        project_id=project_id,
        invoice_date__range=[month_start, month_end],
    )

    # Keep compatibility if approval fields exist in future/legacy schema.
    preinvoice_field_names = {field.name for field in PreInvoice._meta.fields}
    if 'status' in preinvoice_field_names:
        preinvoice_qs = preinvoice_qs.filter(status='approved')
    if 'pm_status' in preinvoice_field_names:
        preinvoice_qs = preinvoice_qs.filter(pm_status='approved')
    if 'admin_status' in preinvoice_field_names:
        preinvoice_qs = preinvoice_qs.filter(admin_status='approved')

    preinvoice_total = preinvoice_qs.aggregate(total_amount=Sum('amount')).get('total_amount') or 0
    if preinvoice_total <= 0:
        return False

    expense_total = FinancialEntry.objects.filter(
        project_id=project_id,
        entry_type='expense',
        pm_status='approved',
        admin_status='approved',
        date__range=[month_start, month_end],
    ).aggregate(total_amount=Sum('amount')).get('total_amount') or 0
    return expense_total >= preinvoice_total


# ------------------- Project Views -------------------
class ProjectView(LoginRequiredMixin, SuccessMessageMixin, generic.ListView):
    template_name = 'sdo/projects/projects.html'
    model = Project 
    context_object_name = "projects"
    
    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["objects_count"] = self.get_queryset().count()
        project_manager_users_id = Project.objects.filter(created_by__org=user.org).values_list('created_by', flat=True)
        project_manager_users = User.objects.filter(pk__in=project_manager_users_id).values('pk', 'first_name', 'last_name')
        context["project_manager_users"] = project_manager_users
        context["all_users"] = User.objects.filter(Q(org=user.org))
        
        users_id = dict(self.request.GET).get('users', [])
        if users_id:
            users_id = list(filter(None, users_id))
            context["filtered_users"] = users_id
            filtering = True
        return context

    def get_queryset(self):
        self_user = self.request.user

        if self.request.has_admin_access:
            queryset =  super().get_queryset().filter(created_by__org=self_user.org)
        else:
            queryset =  super().get_queryset().filter(Q(created_by=self_user) | Q(invited_users=self_user))

        users_id = dict(self.request.GET).get('users', [])
        self_projects = self.request.GET.get('self_projects', None)
        completed_projects = self.request.GET.get('completed_projects', None)
        developing_projects = self.request.GET.get('developing_projects', None)
        null_projects = self.request.GET.get('null_projects', None)
        search = self.request.GET.get('search', None)

        if users_id:
            queryset = queryset.filter(Q(created_by__pk__in=users_id))

        if self_projects:
            queryset = queryset.filter(Q(created_by=self_user))

        if completed_projects:
            queryset = queryset.exclude(Q(tasks__is_completed=False) | (Q(tasks__isnull=True))).distinct()

        if developing_projects:
            queryset = queryset.filter(Q(tasks__is_completed=False)).exclude((Q(tasks__isnull=True))).distinct()

        if null_projects:
            queryset = queryset.filter(Q(tasks__isnull=True))

        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(Q(title__icontains=search))

        return queryset.distinct()


class ProjectCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = Project
    success_message = 'پروژه جدید ایجاد گردید.'
    template_name = 'sdo/projects/projects.html'
    fields = ['title', 'description', 'created_by', 'headline']
    
    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["all_users"] = User.objects.filter(Q(org=user.org))
        return context

    def get_success_url(self) -> str:
        return reverse_lazy('sdo:projects-detail', kwargs={"pk": self.object.id})


class ProjectUpdateView(LoginRequiredMixin, ProjectEditAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Project
    fields = ['title', 'description', 'created_by', 'headline', 'cost_target']
    success_message = 'به‌روزرسانی انجام گردید.'
    template_name = 'sdo/projects/project_details.html'
    
    def get_success_url(self) -> str:
        return reverse_lazy('sdo:projects-detail', kwargs=self.kwargs)

    def form_valid(self, form):
        remove_user_id = self.request.POST.get('remove_user_id', None)
        add_user = self.request.POST.get('add_user', None)
        object = self.get_object()
        if remove_user_id:
            the_user = User.objects.filter(pk=remove_user_id)
            if the_user.exists():
                the_user = the_user.first()
                form.instance = object
                form.instance.invited_users.remove(the_user)
                self.success_message = "عضو از پروژه حذف شد"

        current_user = self.request.user

        if add_user:
            if add_user.isdigit():
                the_user = User.objects.filter(Q(phone=add_user) & Q(org=current_user.org))
            else:
                the_user = User.objects.filter(Q(email__iexact=add_user) | Q(username=add_user) & Q(org=current_user.org))

            if the_user.exists() and the_user.first() == object.created_by:
                the_user = the_user.first()
                messages.warning(self.request, "کاربر انتخاب شده، مدیر پروژه است")
                form.instance = object
                return redirect('sdo:projects-detail', pk=self.kwargs['pk'])

            elif the_user.exists() and the_user.first() not in object.invited_users.all():
                the_user = the_user.first()
                form.instance = object
                form.instance.invited_users.add(the_user)
                self.success_message = "عضو جدید اضافه شد"
                data = {
                    "receptor": the_user.phone,
                    "token": the_user.first_name.replace(" ", "-"),
                    "token2": form.instance.title.replace(" ", "-"),
                    "template": 'sdo-project-invitation'
                }

                if the_user.valid_phone:
                    if send_sms(data, 'project_invite', the_user):
                        self.success_message = "عضو جدید اضافه شد"
                    else:
                        self.success_message = "عضو جدید اضافه شد (خطا در ارسال پیامک)"
                else:
                    self.success_message = "عضو جدید اضافه شد (خطا در ارسال پیامک)"
                    
            elif the_user.exists() and the_user.first() in object.invited_users.all():
                messages.warning(self.request, "این کاربر عضو پروژه بوده است")
                form.instance = object
                return redirect('sdo:projects-detail', pk=self.kwargs['pk'])
            
            else:
                messages.error(self.request, "کاربر موردنظر یافت نشد!")
                form.instance = object
                return redirect('sdo:projects-detail', pk=self.kwargs['pk'])
        return super().form_valid(form)


class ProjectDetailView(LoginRequiredMixin, ProjectEditAccessMixin, SuccessMessageMixin, generic.DetailView):
    template_name = "sdo/projects/project_details.html"
    model = Project

    def get_queryset(self):
        return self.model.objects.filter(pk=self.kwargs['pk'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["all_users"] = User.objects.all()
        return context


class ProjectDeleteView(LoginRequiredMixin, ProjectDeleteAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Project

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(self.request, "پروژه حذف گردید.")
        obj.delete()
        return redirect('sdo:projects')


# ------------------- Task Views -------------------
class TaskView(LoginRequiredMixin, generic.ListView):
    template_name = "sdo/tasks/tasks.html"
    model = Task
    context_object_name = "tasks"

    def get_template_names(self):
        # Check if request is an AJAX request
        is_ajax = self.request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'

        if is_ajax:
            # Return a different template name for AJAX requests
            return ['sdo/tasks/task_card.html']
        else:
            # Use the default template name for non-AJAX requests
            return super().get_template_names()

    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        today = timezone.localtime().now().date()
        tomorrow = today + timedelta(days=1)
        user = self.request.user
        context["objects_count"] = self.get_queryset().count()
        context["priority_numbers"] = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]
        context["today"] = jdatetime.datetime.today().date().strftime("%Y/%m/%d")
        filtering = False

        if self.request.has_admin_access:
            invited_projects = Project.objects.all()
            # all_users = User.objects.all()
        else:
            invited_projects = Project.objects.\
                prefetch_related('invited_users').filter(Q(invited_users=user) | Q(created_by=user))
            # all_users = User.objects.prefetch_related('invited_projects').\
            #     filter(invited_projects__in=invited_projects)
        
        # context["all_users"] = all_users.distinct()
        context["all_projects"] = invited_projects.distinct()

        projects_id = self.request.GET.get('projects', None)
        users_id = dict(self.request.GET).get('users', [])
        task_status = self.request.GET.get('task_status', 'all_incompleted')
        filtering_input = self.request.GET.get('filtering', None)

        if not filtering_input:
            context["default_self_tasks"] = True
        
        if filtering_input:
            filtering = True

        if projects_id and int(projects_id) > 0:
            context["filtered_projects"] = projects_id
            filtering = True
            context["project"] = Project.objects.only('headline').\
                values('headline').get(Q(pk=projects_id))
                        
        if users_id:
            users_id = list(filter(None, users_id))
            context["filtered_users"] = users_id
            filtering = True

        if task_status != 'all_incompleted':
            filtering = True
        
        context["filtering"] = filtering
        return context

    def get_queryset(self):
        today = timezone.localtime().now().date()
        tomorrow = today + timedelta(days=1)
        queryset =  super().get_queryset().\
            select_related('assigned_to').prefetch_related('subtask')
        user = self.request.user
        
        task_status = self.request.GET.get('task_status', 'all_incompleted')
        project_id = self.request.GET.get('projects', None)
        users_id = dict(self.request.GET).get('users', [])
        filtering_input = self.request.GET.get('filtering', None)
        self_tasks = self.request.GET.get('self_tasks', None)
        today_tasks = self.request.GET.get('today_tasks', None)
        perodic_tasks = self.request.GET.get('perodic_tasks', None)
        tomorrow_tasks = self.request.GET.get('tomorrow_tasks', None)
        important_tasks = self.request.GET.get('important', None)
        search = self.request.GET.get('search', None)
        deadline_from = self.request.GET.get('deadline_from', None)
        deadline_to = self.request.GET.get('deadline_to', None)

        if user.is_manager or user.is_superuser:
            queryset = queryset

        elif not (user.is_manager or user.is_superuser):
            invited_projects = Project.objects.prefetch_related('invited_users').filter(Q(invited_users__in=[user]) | Q(created_by=user))
            queryset = queryset.filter(todo_list__in=invited_projects)
        
        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(Q(title__icontains=search))
        else:
            if users_id:
                users_id = list(filter(None, users_id))
                # queryset = queryset.filter(assigned_to__in=users_id)
                tasks_id = list(SubTask.objects.values_list('taskid', flat=True).filter(Q(is_done=False) & Q(assigned_to__in=users_id)).order_by())
                other_tasks_id = list(Task.objects.values_list('id', flat=True).filter(Q(assigned_to__in=users_id)))
                tasks_id.extend(other_tasks_id)
                queryset = queryset.filter(pk__in=tasks_id)

            if deadline_from:
                deadline_from = deadline_from.split('/')
                year = int(deadline_from[0])
                month = int(deadline_from[1])
                day = int(deadline_from[2])
                deadline_from = jdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(Q(deadline__gte=deadline_from))

            if deadline_to:
                deadline_to = deadline_to.split('/')
                year = int(deadline_to[0])
                month = int(deadline_to[1])
                day = int(deadline_to[2])
                deadline_to = jdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(Q(deadline__lte=deadline_to))

            if self_tasks or not filtering_input:
                tasks_id = list(user.subtask_assigned_to.values_list('taskid', flat=True).exclude(Q(is_done=True) & ~Q(taskid__assigned_to=user)).order_by())
                other_tasks_id = list(user.assigned_tasks.values_list('id', flat=True).exclude(Q(is_completed=True)))
                tasks_id.extend(other_tasks_id)
                queryset = queryset.filter(Q(pk__in=tasks_id))
                
            
            if today_tasks and not tomorrow_tasks:
                queryset = queryset.filter(Q(deadline=today))

            if tomorrow_tasks and not today_tasks:
                queryset = queryset.filter(Q(deadline=tomorrow))

            if tomorrow_tasks and today_tasks:
                queryset = queryset.filter(Q(deadline__range=[today, tomorrow]))

            if important_tasks:
                queryset = queryset.filter(Q(important=True))

            if perodic_tasks:
                queryset = queryset.filter(Q(interval__gt=0))

            if task_status:
                if task_status == 'completed':
                    queryset = queryset.filter(is_completed=True).order_by('-deadline')
                elif task_status == 'all_incompleted':
                    queryset = queryset.exclude(is_completed=True)
                elif task_status == 'incompleted':
                    queryset = queryset.filter(Q(is_completed=False) & Q(deadline__gte=today))
                elif task_status == 'expired':
                    queryset = queryset.filter(Q(is_completed=False) & Q(deadline__lt=today))
                elif task_status == 'all':
                    pass

            if project_id:
                queryset = queryset.filter(todo_list=project_id)

        return queryset


class TaskCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = Task
    success_message = 'کار جدید ایجاد گردید.'
    fields = ["title", "description", "deadline", "important", \
        "interval", "assigned_to", "todo_list", "product", "manager_approval_required"]
    template_name = 'sdo/tasks/tasks.html'
    success_url = reverse_lazy('work:tasks')

    def get_success_url(self) -> str:
        object = self.object
        object_pk = object.pk
        return super().get_success_url() + f"?q={object_pk}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if self.request.has_admin_access:
            invited_projects = Project.objects.all()
            all_users = User.objects.all()
        else:
            invited_projects = Project.objects.prefetch_related('invited_users').filter(Q(invited_users=user) | Q(created_by=user))
            all_users = User.objects.prefetch_related('invited_projects').\
                filter(invited_projects__in=invited_projects)
        context["all_users"] = all_users.distinct()
        context["all_projects"] = invited_projects.distinct()
        return context
    
    # def get_success_url(self) -> str:
    #     return reverse_lazy('work:tasks-detail', kwargs={"pk": self.object.id})

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.assigned_to = self.request.user
        response = super(TaskCreateView, self).form_valid(form)

        # Create attachments (optional) from create-task modal upload.
        uploaded_files = self.request.FILES.getlist("attachment_files")
        if uploaded_files:
            attachment_description = self.request.POST.get("attachment_description") or ""
            for uploaded_file in uploaded_files:
                attachment = Atachment(
                    task=self.object,
                    file=uploaded_file,
                    description=attachment_description,
                    user=self.request.user,
                )
                attachment.full_clean()
                attachment.save()

        return response


class TaskDetailView(LoginRequiredMixin, TodoAccessMixin, generic.DetailView):
    template_name = "sdo/tasks/new_task_details.html"
    model = Task
    

    def get_queryset(self):
        return self.model.objects.filter(pk=self.kwargs['pk']).prefetch_related('subtask').select_related('todo_list')

    def get(self, request, *args, **kwargs):
        user = self.request.user
        object = self.get_object()
        comments = object.comments.exclude(seen_by=user)
        user.unreed_comments.filter(comment__task=object).delete()

        for comment in comments:
            comment.seen_by.add(user)
            comment.save()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.get_object()
        context["subtasks"] = task.subtask.all()
        user = self.request.user

        if self.request.has_admin_access:
            invited_projects = Project.objects.all()
        else:
            invited_projects = Project.objects.\
                prefetch_related('invited_users').filter(Q(invited_users=user) | Q(created_by=user))
        
        context["all_projects"] = invited_projects
        context["today"] = timezone.localtime().now().date()
        
        if task.todo_list:
            context["all_users"] = task.todo_list.get_members()
        context["priority_numbers"] = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]
        return context


class TaskUpdateView(LoginRequiredMixin, TodoAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Task
    fields = ['title', 'description', 'todo_list', 'interval', 'assigned_to', \
        'is_completed', 'important', 'product', 'manager_approval_required']
    success_message = 'به‌روزرسانی انجام گردید.'
    template_name = 'sdo/tasks/task_form.html'
    
    def get_success_url(self) -> str:
        return reverse_lazy('work:tasks-detail', kwargs=self.kwargs)

    def post(self, request, *args, **kwargs):
        object = self.get_object()
        is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
        
        if is_ajax:
            is_completed = request.POST.get('is_completed', None)
            chnage_important = request.POST.get('chnage_important', None)
            if is_completed is not None and (self.request.has_admin_access or self.request.user == object.created_by):
                if int(is_completed):
                    object.is_completed = True
                else:
                    object.is_completed = False
            if chnage_important is not None:
                if object.important:
                    object.important = False
                else:
                    object.important = True
            object.save()
        return super(TaskUpdateView, self).post(request, *args, **kwargs)

    def form_valid(self, form):
        user = self.request.user
        if not(user.is_superuser or user.is_manager):
            object = self.get_object()
            form.instance.todo_list = object.todo_list
            form.instance.is_completed = object.is_completed
        response = super(TaskUpdateView, self).form_valid(form)

        # Create attachments (optional) from edit-task modal upload.
        uploaded_files = self.request.FILES.getlist("attachment_files")
        if uploaded_files:
            attachment_description = self.request.POST.get("attachment_description") or ""
            for uploaded_file in uploaded_files:
                attachment = Atachment(
                    task=self.object,
                    file=uploaded_file,
                    description=attachment_description,
                    user=self.request.user,
                )
                attachment.full_clean()
                attachment.save()

        return response


class TaskDeleteView(LoginRequiredMixin, TaskEditAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = Task

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        task_id = obj.pk
        user = self.request.user
        if obj.get_project_manager == user or request.has_admin_access:
            obj.delete()
            messages.success(self.request, "کار حذف گردید.")
        else:
            messages.error(self.request, "عدم دسترسی")
        return redirect('work:tasks')


class TaskMembersView(LoginRequiredMixin, generic.DetailView):
    model = Task
    template_name = 'sdo/tasks/assign_to_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.get_object()
        # context['task_assignment_pk'] = task.assigned_to.pk
        context['users'] = task.todo_list.get_members()
        return context


def task_search_view(request):
    context = {}
    search_input = request.GET.get("q")
    if search_input[-1] == ' ':
        search_input = search_input[:-1]
    user = request.user
    if search_input:
        if "all" in search_input:
            search_input = search_input.replace(" all", "")
            queryset = Task.objects.all()
        else:
            queryset = Task.objects.exclude(Q(is_completed=True))

        if not request.has_admin_access:
            invited_projects = Project.objects.prefetch_related('invited_users').filter(Q(invited_users__in=[user]) | Q(created_by=user))
            queryset = queryset.filter(todo_list__in=invited_projects)

        if search_input.isdigit():
            tasks = queryset.filter(Q(pk=int(search_input)))
        else:
            tasks = queryset.filter(Q(title__icontains=search_input))
    else:
        tasks_id = request.GET.get("tasks_id", None)
        if tasks_id:
            tasks_id = tasks_id.split(",")
            tasks = Task.objects.filter(pk__in=tasks_id)
    context["tasks"] = tasks
    return render(request, "sdo/tasks/task_card.html", context)


def task_card_view(request):
    context = {}
    user = request.user
    tasks = Task.objects.\
        select_related('todo_list', 'assigned_to').\
            prefetch_related('subtask').exclude(is_completed=True)
    if not (user.is_manager or user.is_superuser):
        invited_projects = Project.objects.prefetch_related('invited_users').filter(Q(invited_users__in=[user]) | Q(created_by=user))
        tasks = tasks.filter(todo_list__in=invited_projects)

    context["tasks"] = tasks
    return render(request, "sdo/tasks/task_card.html", context)


# ------------------- SubTask Views -------------------
class SubTaskView(LoginRequiredMixin, SuccessMessageMixin, generic.ListView):
    model = SubTask
    template_name = 'sdo/subtasks/subtasks_list.html'
    context_object_name = 'subtasks'

    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        current_user = self.request.user
        today = timezone.localtime().now().date()
        tomorrow = today + timedelta(days=1)
        context["objects_count"] = self.get_queryset().count()
        context["today"] = today
        user_tasks = SubTask.objects.select_related('taskid').\
            filter(Q(assigned_to=current_user) & Q(is_done=False)).values('taskid', 'taskid__title')\
                .order_by().distinct()
        context["user_tasks"] = user_tasks
        context["priority_numbers"] = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]
        return context
    
    def get_queryset(self):
        current_user = self.request.user
        if current_user.is_main_manager:
            queryset = SubTask.objects.all()
        else:
            queryset = self.model.objects.select_related('taskid').\
                filter(Q(assigned_to=current_user)|(~Q(assigned_to=current_user) & Q(doer=current_user))).\
                    order_by('deadline')
        today = timezone.localtime().now().date()
        tomorrow = today + timedelta(days=1)

        subtask_status = self.request.GET.get('subtask_status', 'all_incompleted')
        tomorrow_subtasks = self.request.GET.get('tomorrow_subtasks', None)
        deadline_from = self.request.GET.get('deadline_from', None)
        deadline_to = self.request.GET.get('deadline_to', None)
        search = self.request.GET.get('search', None)
        user_tasks = self.request.GET.get('tasks', None)
        assigned_subtasks = self.request.GET.get('assigned_subtasks', None)
        exclude_finals = self.request.GET.get('exclude_finals', None)


        if self.request.GET:
            today_subtasks = self.request.GET.get('today_subtasks', None)
            self_subtasks = self.request.GET.get('self_subtasks', None)
        else:
            today_subtasks = 'on'
            self_subtasks = 'on'

        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(Q(subtask_description__icontains=search))

        if assigned_subtasks:
            queryset = queryset.filter((~Q(assigned_to=current_user) & Q(doer=current_user)))

        if exclude_finals:
            queryset = queryset.exclude(is_final=True)

        if deadline_from:
            if '-' in deadline_from:
                queryset = queryset.filter(Q(deadline__gte=deadline_from))
            else:
                deadline_from = deadline_from.split('/')
                year = int(deadline_from[0])
                month = int(deadline_from[1])
                day = int(deadline_from[2])
                deadline_from = jdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(Q(deadline__gte=deadline_from))

        if deadline_to:
            if '-' in deadline_to:
                queryset = queryset.filter(Q(deadline__lte=deadline_to))
            else:
                deadline_to = deadline_to.split('/')
                year = int(deadline_to[0])
                month = int(deadline_to[1])
                day = int(deadline_to[2])
                deadline_to = jdatetime.date(year, month, day).togregorian()
                queryset = queryset.filter(Q(deadline__lte=deadline_to))

        if subtask_status:
            if subtask_status == 'completed':
                queryset = queryset.filter(is_done=True).order_by('-deadline')
            elif subtask_status == 'all_incompleted':
                queryset = queryset.exclude(is_done=True)
            elif subtask_status == 'incompleted':
                queryset = queryset.filter(Q(is_done=False) & Q(deadline__gte=today))
            elif subtask_status == 'expired':
                queryset = queryset.filter(Q(is_done=False) & Q(deadline__lt=today))
            elif subtask_status == 'all':
                pass

        if self_subtasks:
            queryset = queryset.filter(Q(assigned_to=current_user))

        if today_subtasks and not tomorrow_subtasks:
            queryset = queryset.filter(Q(deadline=today))

        if tomorrow_subtasks and not today_subtasks:
            queryset = queryset.filter(Q(deadline=tomorrow))

        if tomorrow_subtasks and today_subtasks:
            queryset = queryset.filter(Q(deadline__range=[today, tomorrow]))

        if user_tasks and user_tasks  != "all":
            queryset = queryset.filter(Q(taskid=user_tasks))
        
        return queryset
        

class SubTaskCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = SubTask
    success_message = 'زیرمجموعه ایجاد گردید.'
    fields = ["taskid", "subtask_description", "is_done", "priority", "assigned_to",]
    template_name = "sdo/subtasks/subtask_form.html"
    
    def get_success_url(self) -> str:
        if self.request.POST.get('next_page_url', None):
            if self.request.POST['next_page_url'] == 'subtasks':
                prev_url = self.request.META.get('HTTP_REFERER')
                if '/subtasks/' in prev_url:
                    return prev_url
                return reverse_lazy('work:tasks')
        return reverse_lazy('work:tasks-detail', kwargs={"pk": self.request.POST['taskid']})

    def form_invalid(self, form):
        for field in form:
            for error in field.errors:
                messages.error(self.request, error)
                return redirect(self.get_success_url())
        return  super().form_invalid(form)

    def form_valid(self, form):
        taskid = form.cleaned_data['taskid']
        if taskid.get_subtasks_count() > 30:
            form.add_error('taskid', 'این کار به حداکثر تعداد زیرمجموعه کار رسیده است')
            return self.form_invalid(form)

        form.instance.doer = self.request.user
        deadline_input = self.request.POST['deadline'].split('/')
        year = int(deadline_input[0])
        month = int(deadline_input[1])
        day = int(deadline_input[2])
        deadline = jdatetime.date(year, month, day).togregorian()
        form.instance.deadline = deadline
        
        assigned_user = form.cleaned_data['assigned_to']
        if not self.request.user.is_main_manager:
            if assigned_user != self.request.user:
                assigned_user_priority = SubTask.objects.\
                    only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                    filter(Q(assigned_to=assigned_user) & Q(deadline=deadline)).\
                        aggregate(Sum('priority'))['priority__sum']
                if assigned_user_priority is None:
                    assigned_user_priority = 0
                assigned_user_free_time = assigned_user.work_time - assigned_user_priority
                if assigned_user_free_time <= 0:
                    form.add_error('assigned_to', 'همکار موردنظر در این روز مشغول است')
                    return self.form_invalid(form)
            else:
                assigned_user_priority = SubTask.objects.\
                    only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                    filter(Q(assigned_to=assigned_user) & Q(deadline=deadline)).\
                        aggregate(Sum('priority'))['priority__sum']
                if assigned_user_priority is None:
                    assigned_user_priority = 0
                assigned_user_free_time = assigned_user.work_time - assigned_user_priority
                if assigned_user_free_time <= -5:
                    form.add_error('assigned_to', 'شما نهایتا تا ۵ ساعت اضافه کاری دارید')
                    return self.form_invalid(form)

        return super(SubTaskCreateView, self).form_valid(form)


class SubTaskUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = SubTask
    fields = ['subtask_description', 'is_done', 'priority', 'assigned_to']
    success_message = 'تغییرات ثبت گردید.'
    template_name = 'sdo/subtasks/subtask_form.html'

    def get_success_url(self) -> str:
        object = self.get_object()
        task_id = object.taskid.pk

        if self.request.POST.get('next_page_url', None):
            if self.request.POST['next_page_url'] == 'subtasks':
                prev_url = self.request.META.get('HTTP_REFERER')
                if '/subtasks/' in prev_url:
                    return prev_url
                return reverse_lazy('work:tasks')
        return reverse_lazy('work:tasks-detail', kwargs={"pk": task_id})
    
  

    def form_invalid(self, form):
        for field in form:
            for error in field.errors:
                messages.error(self.request, error)
                return redirect(self.get_success_url())
        return  super().form_invalid(form)
    
    def form_valid(self, form):
        if self.request.POST.get('deadline', None):
            deadline_input = self.request.POST['deadline'].split('/')
            year = int(deadline_input[0])
            month = int(deadline_input[1])
            day = int(deadline_input[2])
            deadline = jdatetime.date(year, month, day).togregorian()
            form.instance.deadline = deadline

            now = datetime.now()
            if now.hour >= 23 and form.cleaned_data['is_done']:
                form.add_error('is_done', 'انجام کار بعد از ساعت 23:00 امکان پذیر نمیباشد!')
                return self.form_invalid(form)

            if self.get_object().deadline < deadline and not self.get_object().is_final:
                form.add_error('subtask_description', 'دفعات مجاز تمدید تاریخ: ۰')
                return self.form_invalid(form)
                # if form.instance.editing_times > 1 and not self.request.user.is_main_manager:
                #     form.add_error('subtask_description', 'دفعات مجاز تمدید تاریخ: ۲')
                #     return self.form_invalid(form)
                # elif not form.instance.is_final:
            
            # form.instance.editing_times += 1


            assigned_user = form.cleaned_data['assigned_to']
            if not self.request.user.is_main_manager:
                if assigned_user != self.request.user:
                    assigned_user_priority = SubTask.objects.\
                        only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                        filter(Q(assigned_to=assigned_user) & Q(deadline=deadline)).\
                            aggregate(Sum('priority'))['priority__sum']
                    if assigned_user_priority is None:
                        assigned_user_priority = 0
                    assigned_user_free_time = assigned_user.work_time - assigned_user_priority
                    if assigned_user_free_time < 0:
                        form.add_error('assigned_to', 'همکار موردنظر در این روز مشغول است')
                        return self.form_invalid(form)
                else:
                    assigned_user_priority = SubTask.objects.\
                        only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                        filter(Q(assigned_to=assigned_user) & Q(deadline=deadline)).\
                            aggregate(Sum('priority'))['priority__sum']
                    if assigned_user_priority is None:
                        assigned_user_priority = 0
                    assigned_user_free_time = assigned_user.work_time - assigned_user_priority
                    if assigned_user_free_time < -5:
                        form.add_error('assigned_to', 'شما نهایتا تا ۵ ساعت اضافه کاری دارید')
                        return self.form_invalid(form)
                
        return super(SubTaskUpdateView, self).form_valid(form)

    def get_queryset(self):
        return self.model.objects.filter(pk=self.kwargs['pk'])
    
    
class SubtaskDeleteView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = SubTask

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        obj_task_id = obj.taskid.pk
        user = self.request.user
        if obj.doer == user or request.has_admin_access:
            obj.delete()
            messages.success(self.request, "زیرمجموعه حذف گردید.")
        else:
            messages.error(self.request, "عدم دسترسی")
        return redirect('work:tasks')

  
# ------------------- Comment Views -------------------
class CommentCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = Comment
    fields = ["message"]
    
    def get_success_url(self) -> str:
        return reverse_lazy('work:tasks-detail', kwargs={"pk": self.object.task.id})

    def form_valid(self, form):
        form.instance.user = self.request.user
        task_id = self.request.POST.get("task", None)
        if task_id:
            try:
                task = Task.objects.get(pk=task_id)
            except:
                messages.error(self.request, "خطا")
                return redirect('work:tasks-detail', pk=self.object.task.id)
            else:
                form.instance.task = task
        return super(CommentCreateView, self).form_valid(form)


# ------------------- AtachmentFiles Views -------------------
class AtachmentCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = Atachment
    fields = ["file", "task", "description"]
    success_message = "فایل آپلود گردید"
    
    def get_success_url(self) -> str:
        return reverse_lazy('work:tasks-detail', kwargs={"pk": self.object.task.id})

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super(AtachmentCreateView, self).form_valid(form)
    

# ---------------------------------- Ajax Views ----------------------------------
# --------------------------------------------------------------------------------
class AttachmentCreateAjaxView(LoginRequiredMixin, TodoAccessMixin, View):
    def post(self, request, *args, **kwargs):
        task_id = request.POST.get("task") or request.POST.get("task_id")
        description = request.POST.get("description") or ""

        if not task_id:
            return JsonResponse({"error": "task is required"}, status=400)

        files = request.FILES.getlist("file")
        if not files:
            # Also allow single file payload under "files"
            single = request.FILES.get("files") or request.FILES.get("file")
            files = [single] if single else []

        if not files:
            return JsonResponse({"error": "file is required"}, status=400)

        try:
            task = Task.objects.get(pk=task_id)
        except Task.DoesNotExist:
            return JsonResponse({"error": "Invalid task"}, status=404)

        def _file_is_image(uploaded):
            ct = getattr(uploaded, "content_type", "") or ""
            return ct.startswith("image/")

        def _format_size(size):
            try:
                size = float(size)
            except Exception:
                return ""
            for unit in ["B", "KB", "MB", "GB", "TB"]:
                if size < 1024:
                    return f"{size:.0f} {unit}" if unit != "B" else f"{int(size)} {unit}"
                size /= 1024
            return f"{size:.0f} TB"

        attachments_payload = []
        from django.core.exceptions import ValidationError

        for uploaded_file in files:
            attachment = Atachment(
                task=task,
                file=uploaded_file,
                description=description,
                user=request.user,
            )
            try:
                attachment.full_clean()
                attachment.save()
            except ValidationError as e:
                # Return first validation error (good enough for frontend handling)
                message = str(e)
                return JsonResponse({"error": message}, status=400)

            attachments_payload.append(
                {
                    "id": attachment.pk,
                    "file_url": attachment.file.url if attachment.file else "",
                    "download_url": attachment.file.url if attachment.file else "",
                    "file_name": attachment.get_filename() if hasattr(attachment, "get_filename") else "",
                    "file_size_display": _format_size(getattr(uploaded_file, "size", "")),
                    "description": attachment.description or "",
                    "created_at_display": getattr(attachment, "get_created_at__date", "") or "",
                    "user_name": attachment.user.get_full_name() if attachment.user else "",
                    "is_image": _file_is_image(uploaded_file),
                }
            )

        return JsonResponse({"success": True, "attachments": attachments_payload})


class SubTaskCreateViewAjax(LoginRequiredMixin, SuccessMessageMixin, View):
    model = SubTask
    fields = ["taskid", "subtask_description", "is_done", "priority", "assigned_to",]

    def post(self, request, *args, **kwargs):
        import time
        # time.sleep(2)
        taskid = request.POST.get('taskid')
        subtask_description = request.POST.get('subtask_description')
        is_done = request.POST.get('is_done')
        priority = request.POST.get('priority')
        assigned_to = request.POST.get('assigned_to')
        deadline = request.POST.get('deadline')

        try:
            # Create the model object
            if taskid:
                taskid = Task.objects.get(Q(pk=taskid))

            if assigned_to:
                assigned_to = User.objects.get(Q(pk=assigned_to))

            if deadline :
                deadline = deadline.split('/')
                year = int(deadline[0])
                month = int(deadline[1])
                day = int(deadline[2])
                deadline = jdatetime.date(year, month, day).togregorian()

            if not self.request.user.is_main_manager:
                if assigned_to != self.request.user:
                    assigned_user_priority = SubTask.objects.\
                        only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                        filter(Q(assigned_to=assigned_to) & Q(deadline=deadline)).\
                            aggregate(Sum('priority'))['priority__sum']
                    if assigned_user_priority is None:
                        assigned_user_priority = 0
                    assigned_user_free_time = assigned_to.work_time - assigned_user_priority
                    if assigned_user_free_time < 0:
                        data = {'error': f'همکار در این روز مشغول است.'}
                        return JsonResponse(data, status=400)
            
            new_obj = SubTask()
            new_obj.taskid = taskid
            new_obj.subtask_description = subtask_description
            new_obj.is_done = is_done
            new_obj.priority = priority
            new_obj.assigned_to = assigned_to
            new_obj.deadline = deadline
            new_obj.doer = request.user
            new_obj.save()

            data = {'message': f'new SubTask created successfully.', 'subtask_id': new_obj.pk}
            return JsonResponse(data)
        except Exception as e:
            data = {'error': f'Error occurred during SubTask creation. error: {e}'}
            return JsonResponse(data, status=400)
            

class TaskUpdateAjaxView(LoginRequiredMixin, SuccessMessageMixin, View):
    model = Task

    def post(self, request, pk):
        is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
        if is_ajax:
            try:
                # Retrieve the model instance
                instance = self.model.objects.get(id=pk)

                # Get the field name and value from POST data
                field_name = request.POST.get('field_name')
                field_value = request.POST.get('field_value')

                if field_name == 'assigned_to':
                    field_value = User.objects.get(Q(pk=field_value))

                if field_name == 'todo_list':
                    field_value = Project.objects.get(Q(pk=field_value))

                elif field_name == 'deadline':
                    field_value = field_value.split('/')
                    year = int(field_value[0])
                    month = int(field_value[1])
                    day = int(field_value[2])
                    field_value = jdatetime.date(year, month, day).togregorian()

                # Update the specified field
                setattr(instance, field_name, field_value)

                # Save the changes
                instance.save()

                # Return a success response
                return JsonResponse({'message': 'Success'})

            except self.model.DoesNotExist:
                # Return an error response if the model doesn't exist
                return JsonResponse({'message': 'Model does not exist'}, status=404)

        # Return an error response if the request is not AJAX
        return JsonResponse({'message': 'Invalid request'}, status=400)


class SubTaskUpdateAjaxView(LoginRequiredMixin, SuccessMessageMixin, View):
    model = SubTask

    def post(self, request, pk):
        is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
        if is_ajax:
            try:
                # Retrieve the model instance
                instance = self.model.objects.get(id=pk)

                if instance.is_final and \
                        request.user != instance.taskid.get_project_manager and \
                        not request.has_admin_access:
                    return JsonResponse({'error': 'دسترسی مدیر پروژه نیاز است'}, status=403)

                # Get the field name and value from POST data
                field_name = request.POST.get('field_name')
                field_value = request.POST.get('field_value')

                now = datetime.now()
                if field_name == 'is_done' and field_value == '1':
                    if now.hour >= 23:
                        return JsonResponse({'error': 'عدم امکان ثبت کار بعد از ساعت 23:00'}, status=403)
    
                if field_name == 'is_done' and field_value == '0':

                    if request.user.is_main_manager:
                        new_subtask = SubTask(taskid=instance.taskid, priority=0)
                        new_subtask.subtask_description = 'بررسی مجدد و رفع ایرادات (عدم تایید توسط مدیریت)'
                        new_subtask.assigned_to = instance.taskid.get_project_manager
                        new_subtask.doer = request.user
                        new_subtask.deadline = datetime.today().date() + timedelta(days=1)
                        new_subtask.save()

                if field_name in ['subtask_description', 'assigned_to']:
                    if not (self.request.has_admin_access or \
                            instance.doer == self.request.user or \
                        self.request.user == instance.taskid.get_project_manager):
                        return JsonResponse({'error': 'دسترسی مدیر پروژه نیاز است'}, status=403)

                if field_name == 'assigned_to':
                    field_value = User.objects.get(Q(pk=field_value))
                    assigned_to = field_value
                    if not self.request.user.is_main_manager:
                        if assigned_to != self.request.user:
                            assigned_user_priority = SubTask.objects.\
                                only('assigned_to', 'deadline').values('assigned_to', 'priority').\
                                filter(Q(assigned_to=assigned_to) & Q(deadline=instance.deadline)).\
                                    aggregate(Sum('priority'))['priority__sum']
                            if assigned_user_priority is None:
                                assigned_user_priority = 0
                            assigned_user_free_time = assigned_to.work_time - assigned_user_priority
                            if assigned_user_free_time < 0:
                                data = {'error': f'همکار در این روز مشغول است.'}
                                return JsonResponse(data, status=400)

                elif field_name == 'deadline':
                    field_value = field_value.split('/')
                    year = int(field_value[0])
                    month = int(field_value[1])
                    day = int(field_value[2])
                    field_value = jdatetime.date(year, month, day).togregorian()
                    if (field_value > instance.deadline):
                        instance.editing_times += 1
                        if (self.request.user == instance.assigned_to) and not instance.is_final:
                            new_user_coin_history = UserCoinHistory(user=self.request.user)
                            new_user_coin_history.coins = 50
                            new_user_coin_history.type = 0
                            new_user_coin_history.subject = 'deadline_update'
                            new_user_coin_history.save()

                # Update the specified field
                setattr(instance, field_name, field_value)

                # Save the changes
                instance.save()

                # Return a success response
                return JsonResponse({'message': 'Success'})

            except self.model.DoesNotExist:
                # Return an error response if the model doesn't exist
                return JsonResponse({'message': 'Model does not exist'}, status=404)

        # Return an error response if the request is not AJAX
        return JsonResponse({'message': 'Invalid request'}, status=400)


class SubtaskDeleteViewAjax(LoginRequiredMixin, generic.DeleteView):
    model = SubTask
    
    success_url = reverse_lazy('work:tasks')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if request.user != self.object.taskid.get_project_manager and \
                not request.has_admin_access:
            return JsonResponse({'message': 'دسترسی مدیر پروژه نیاز است'}, status=403)
        return super().post(request, *args, **kwargs)


def load_project_users(request):
    is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
    invited_users_template_name = "sdo/dropdown_list_options/invited_users.html"
    if is_ajax:
        project_id = request.GET.get('project_id', None)
        if project_id:
            project = get_object_or_404(Project, pk=int(project_id))
            data = {}
            users = project.get_members()
            users = render_to_string(invited_users_template_name, {"all_users": users})
            data["users"] = users
            data["project_is_loss_warning"] = _is_project_in_loss_current_month(project.id)
            
            return JsonResponse(data)
    return HttpResponseNotFound()


def load_project_financial_status(request):
    project_id = request.GET.get('project_id', None)
    if not project_id:
        return JsonResponse({'ok': False, 'message': 'project_id is required'}, status=400)

    try:
        project = get_object_or_404(Project, pk=int(project_id))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'message': 'invalid project_id'}, status=400)

    return JsonResponse({
        'ok': True,
        'project_id': project.id,
        'project_is_loss_warning': _is_project_in_loss_current_month(project.id),
    })


class ManagementView(LoginRequiredMixin, generic.ListView):
    model = SubTask
    template_name = 'sdo/management.html'
    context_object_name = "subtasks"

    def get_queryset(self):
        qs = super().get_queryset().exclude(Q(is_final=True) | Q(assigned_to=self.request.user))
        today = datetime.today().date()
        last_month = today - timedelta(days=30)
        qs = qs.filter(Q(deadline__gte=last_month), Q(doer=self.request.user))

        return qs
    

class OKRSettingsView(LoginRequiredMixin, generic.ListView):
    template_name = 'sdo/okr_settings.html'
    model = OKRSettings
    context_object_name = 'objects'
    paginate_by = 600

    def get(self, request, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager or user.is_crm_admin):
            return render(request, 'error_pages/page_403.html',status=403)
        return super().get(request, **kwargs)


    def get_queryset(self):
        org = self.request.user.org
        last_okr_settings = OKRSettings.objects.filter(organization=org).order_by('-created_at').first()

        if last_okr_settings:
            queryset = last_okr_settings.okr_items.all()
        else:
            queryset = OKRItem.objects.none()
        # filters:
        selected_okr_id = self.request.GET.get('selected_okr_id', None)
        selected_user_id = self.request.GET.get('selected_user_id', None)
        deadline_start = self.request.GET.get('deadline_start', None)
        deadline_end = self.request.GET.get('deadline_end', None)

        if selected_okr_id:
            okr_settings = OKRSettings.objects.get(id=selected_okr_id)
            queryset = okr_settings.okr_items.all()

        if selected_user_id:
            queryset = queryset.filter(user=selected_user_id)
        
        if deadline_start:
            queryset = queryset.filter(deadline__gte=convert_to_gregorian(deadline_start))

        if deadline_end:
            queryset = queryset.filter(deadline__lte=convert_to_gregorian(deadline_end))

        return queryset

    def get_context_data(self, **kwargs):
        context =  super().get_context_data(**kwargs)  
        org = self.request.user.org
        context['all_users'] = User.objects.filter(org=org) 
        context['all_okrs'] = OKRSettings.objects.filter(organization=org).order_by('-created_at')

        selected_okr_id = self.request.GET.get('selected_okr_id', None)
        if selected_okr_id:
            okr_settings = OKRSettings.objects.get(id=selected_okr_id)
            context['last_okr_settings'] = okr_settings.title
        else:
            context['last_okr_settings'] = OKRSettings.objects.filter(organization=org).order_by('-created_at').first()
            
        return context
    
    