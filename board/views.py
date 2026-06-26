from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse
from django.db.models import Q, Count, Max
from django.contrib import messages
from accounts.mixins import AdminAccessMixin
from .models import Board, BoardTask
from sdo.models import Project
from .forms import BoardForm, BoardTaskForm
from accounts.models import User
import jdatetime as basejdatetime


def _accessible_boards_for_user(user):
    return Board.objects.filter(
        Q(project__created_by=user) | Q(project__invited_users=user)
    ).distinct()


def _accessible_projects_for_user(user):
    return Project.objects.filter(
        Q(created_by=user) | Q(invited_users=user)
    ).distinct()


def _can_edit_task(user, task):
    return bool(task.created_by_id == user.id or task.assigned_to_id == user.id)


def _parse_jalali_input(value):
    if value is None:
        return None

    raw = str(value).strip()
    if not raw:
        return None

    normalized = raw.replace('-', '/')
    persian_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')
    arabic_digits = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    normalized = normalized.translate(persian_digits).translate(arabic_digits)

    year, month, day = map(int, normalized.split('/'))
    return basejdatetime.date(year, month, day).togregorian()


class BoardListView(LoginRequiredMixin, ListView):
    model = Board
    template_name = 'board/board_list.html'
    context_object_name = 'boards'

    def _get_user_projects(self):
        return _accessible_projects_for_user(self.request.user)

    def get_queryset(self):
        search = self.request.GET.get('search', '').strip()
        project_id = self.request.GET.get('project', '').strip()
        user_projects = self._get_user_projects()

        queryset = Board.objects.filter(
            project__in=user_projects,
            is_active=True
        ).select_related('project', 'created_by').annotate(
            total_tasks=Count('board_tasks', distinct=True),
            done_tasks=Count('board_tasks', filter=Q(board_tasks__status='done'), distinct=True),
            in_progress_tasks=Count('board_tasks', filter=Q(board_tasks__status='in_progress'), distinct=True),
            todo_tasks=Count('board_tasks', filter=Q(board_tasks__status='todo'), distinct=True),
        )

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(project__title__icontains=search)
            )

        if project_id:
            try:
                queryset = queryset.filter(project_id=int(project_id))
            except (TypeError, ValueError):
                pass

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_projects = self._get_user_projects()
        search = self.request.GET.get('search', '').strip()
        selected_project_id = self.request.GET.get('project', '').strip()
        context['search'] = search
        context['selected_project_id'] = selected_project_id
        context['user_projects'] = user_projects.order_by('title')
        create_board_form = kwargs.get('create_board_form')
        if not create_board_form:
            create_board_form = BoardForm()
            create_board_form.fields['project'].queryset = user_projects.order_by('title')
        context['create_board_form'] = create_board_form
        context['active_filters_count'] = len([v for v in [search, selected_project_id] if v])
        return context

    def post(self, request, *args, **kwargs):
        user_projects = self._get_user_projects()
        form = BoardForm(request.POST)
        form.fields['project'].queryset = user_projects.order_by('title')

        if form.is_valid():
            board = form.save(commit=False)
            board.created_by = request.user
            board.save()
            messages.success(request, 'برد با موفقیت ایجاد شد.')
            return redirect('board:board-list')

        queryset = self.get_queryset()
        context = self.get_context_data(object_list=queryset, create_board_form=form)
        return self.render_to_response(context)


class BoardDetailView(LoginRequiredMixin, DetailView):
    model = Board
    template_name = 'board/board_detail.html'
    context_object_name = 'board'

    def get_queryset(self):
        user = self.request.user
        user_projects = Project.objects.filter(
            Q(created_by=user) | Q(invited_users=user)
        ).distinct()
        return Board.objects.filter(project__in=user_projects).select_related('project', 'created_by')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        board = self.object
        user = self.request.user

        search = self.request.GET.get('q', '').strip()
        assigned_to = self.request.GET.get('assigned_to', '').strip()
        priority = self.request.GET.get('priority', '').strip()
        only_overdue = self.request.GET.get('overdue', '').strip() == '1'
        only_mine = self.request.GET.get('mine', '').strip() == '1'

        STATUS_CHOICES = [
            ('todo', 'شروع نشده'),
            ('in_progress', 'در حال انجام'),
            ('done', 'تمام شده'),
        ]
        
        statuses = [{'value': val, 'label': label} for val, label in STATUS_CHOICES]
        context['statuses'] = statuses

        tasks_qs = BoardTask.objects.filter(board=board).select_related('assigned_to', 'created_by')

        if search:
            tasks_qs = tasks_qs.filter(Q(title__icontains=search) | Q(description__icontains=search))

        if assigned_to:
            try:
                tasks_qs = tasks_qs.filter(assigned_to_id=int(assigned_to))
            except (TypeError, ValueError):
                pass

        if priority in ['low', 'medium', 'high', 'urgent']:
            tasks_qs = tasks_qs.filter(priority=priority)

        if only_overdue:
            from jdatetime import datetime as jdatetime
            today = jdatetime.now().date()
            tasks_qs = tasks_qs.filter(due_date__lt=today).exclude(status='done')

        if only_mine:
            tasks_qs = tasks_qs.filter(assigned_to=user)

        tasks_by_status = {}
        for status_value, status_label in STATUS_CHOICES:
            tasks = tasks_qs.filter(status=status_value).order_by('-created_at', '-id')
            tasks_by_status[status_value] = list(tasks)
        context['tasks_by_status'] = tasks_by_status

        project = board.project
        members = project.get_members()
        context['members'] = list(members)
        user_tasks = tasks_qs.filter(assigned_to=user)
        context['user_tasks'] = user_tasks

        context['priority_choices'] = BoardTask.PRIORITY_CHOICES
        context['filters'] = {
            'q': search,
            'assigned_to': assigned_to,
            'priority': priority,
            'overdue': only_overdue,
            'mine': only_mine,
        }
        context['active_filters_count'] = len([
            v for v in [search, assigned_to, priority, '1' if only_overdue else '', '1' if only_mine else ''] if v
        ])
        context['total_tasks_filtered'] = tasks_qs.count()
        context['completed_tasks_filtered'] = tasks_qs.filter(status='done').count()

        return context


class BoardCreateView(LoginRequiredMixin, CreateView):
    model = Board
    form_class = BoardForm
    template_name = 'board/board_form.html'

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        
        messages.success(self.request, 'برد با موفقیت ایجاد شد.')
        return response

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        user_projects = _accessible_projects_for_user(self.request.user)
        kwargs['initial'] = {'project': user_projects.first()}
        return kwargs

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user_projects = _accessible_projects_for_user(self.request.user)
        form.fields['project'].queryset = user_projects
        return form


class BoardUpdateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        board = get_object_or_404(_accessible_boards_for_user(request.user), pk=pk)
        user_projects = _accessible_projects_for_user(request.user).order_by('title')

        form = BoardForm(request.POST, instance=board)
        form.fields['project'].queryset = user_projects

        if not form.is_valid():
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [str(e) for e in error_list]
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        board = form.save()
        return JsonResponse({
            'success': True,
            'board': {
                'id': board.id,
                'title': board.title or '',
                'description': board.description or '',
                'project_id': board.project_id,
                'project_title': board.project.title if board.project_id else '',
                'detail_url': reverse('board:board-detail', kwargs={'pk': board.pk}),
            }
        })


class BoardDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        board = get_object_or_404(_accessible_boards_for_user(request.user), pk=pk)
        if board.created_by_id != request.user.id:
            return JsonResponse(
                {'success': False, 'error': 'فقط سازنده برد امکان حذف آن را دارد.'},
                status=403
            )
        board_id = board.pk
        board.delete()
        return JsonResponse({'success': True, 'board_id': board_id})


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = BoardTask
    form_class = BoardTaskForm
    template_name = 'board/task_form.html'

    def _get_board(self):
        board_id = self.kwargs.get('board_id')
        return get_object_or_404(_accessible_boards_for_user(self.request.user), pk=board_id)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        board = self._get_board()
        kwargs['board'] = board
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        status = self.request.GET.get('status')
        if status in ['todo', 'in_progress', 'done']:
            initial['status'] = status
        initial['assigned_to'] = self.request.user.id
        return initial

    def form_valid(self, form):
        user = self.request.user
        board = self._get_board()
        form.instance.board = board
        form.instance.created_by = user
        
        if not form.instance.status:
            form.instance.status = 'todo'
        
        max_order = BoardTask.objects.filter(board=board, status=form.instance.status).aggregate(
            max_order=Max('order')
        )['max_order'] or 0
        form.instance.order = max_order + 1
        
        response = super().form_valid(form)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            task = self.object
            assigned_user = task.assigned_to
            assigned_name = ''
            assigned_initial = ''
            if assigned_user:
                assigned_name = assigned_user.get_full_name() or assigned_user.username
                assigned_initial = assigned_name[:1].upper() if assigned_name else ''

            is_mine = bool(task.assigned_to_id == self.request.user.id)
            is_creator = bool(task.created_by_id == self.request.user.id)
            can_edit = _can_edit_task(self.request.user, task)

            return JsonResponse({
                'success': True,
                'task': {
                    'id': task.id,
                    'title': task.title or '',
                    'description': task.description or '',
                    'priority': task.priority,
                    'status': task.status,
                    'assigned_name': assigned_name,
                    'assigned_initial': assigned_initial,
                    'assigned_to_id': task.assigned_to_id,
                    'due_date': task.get_due_date if task.due_date else '',
                    'is_overdue': task.is_overdue,
                    'is_mine': is_mine,
                    'is_creator': is_creator,
                    'can_edit': can_edit,
                }
            })

        messages.success(self.request, 'کار با موفقیت ایجاد شد.')
        return response

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [str(e) for e in error_list]
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        return super().form_invalid(form)

    def get_success_url(self):
        return reverse('board:board-detail', kwargs={'pk': self.object.board.pk})


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = BoardTask
    form_class = BoardTaskForm
    template_name = 'board/task_form.html'

    def get_queryset(self):
        user = self.request.user
        return BoardTask.objects.filter(
            Q(board__project__created_by=user) | Q(board__project__invited_users=user)
        ).filter(
            Q(created_by=user) | Q(assigned_to=user)
        ).distinct()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['board'] = self.object.board
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)

        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            task = self.object
            assigned_user = task.assigned_to
            assigned_name = ''
            assigned_initial = ''
            if assigned_user:
                assigned_name = assigned_user.get_full_name() or assigned_user.username
                assigned_initial = assigned_name[:1].upper() if assigned_name else ''

            is_mine = bool(task.assigned_to_id == self.request.user.id)
            is_creator = bool(task.created_by_id == self.request.user.id)
            can_edit = _can_edit_task(self.request.user, task)

            return JsonResponse({
                'success': True,
                'task': {
                    'id': task.id,
                    'title': task.title or '',
                    'description': task.description or '',
                    'priority': task.priority,
                    'status': task.status,
                    'assigned_name': assigned_name,
                    'assigned_initial': assigned_initial,
                    'assigned_to_id': task.assigned_to_id,
                    'due_date': task.get_due_date if task.due_date else '',
                    'is_overdue': task.is_overdue,
                    'is_mine': is_mine,
                    'is_creator': is_creator,
                    'can_edit': can_edit,
                }
            })

        return response

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [str(e) for e in error_list]
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        return super().form_invalid(form)

    def get_success_url(self):
        return reverse('board:board-detail', kwargs={'pk': self.object.board.pk})


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    model = BoardTask

    def get_queryset(self):
        user = self.request.user
        return BoardTask.objects.filter(
            Q(board__project__created_by=user) | Q(board__project__invited_users=user)
        ).distinct()

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.created_by_id != request.user.id:
            return JsonResponse(
                {'success': False, 'error': 'فقط ایجاد کننده کار امکان حذف آن را دارد.'},
                status=403
            )
        board_pk = self.object.board.pk
        task_id = self.object.pk
        self.object.delete()
        messages.success(request, 'کار با موفقیت حذف شد.')
        return JsonResponse({
            'success': True,
            'task_id': task_id,
            'redirect': reverse('board:board-detail', kwargs={'pk': board_pk})
        })

    def delete(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)


class TaskMoveView(LoginRequiredMixin, View):
    def post(self, request, task_id):
        user = request.user
        task = get_object_or_404(
            BoardTask.objects.filter(
                Q(board__project__created_by=user) | Q(board__project__invited_users=user)
            ).filter(
                Q(created_by=user) | Q(assigned_to=user)
            ).distinct(),
            pk=task_id
        )
        new_status = request.POST.get('status_id')
        new_order = request.POST.get('order', 0)

        if new_status in ['todo', 'in_progress', 'done']:
            task.status = new_status
            try:
                task.order = int(new_order)
            except (TypeError, ValueError):
                task.order = 0
            task.save()
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'error': 'وضعیت نامعتبر است'}, status=400)


class TaskDataView(LoginRequiredMixin, View):
    def get(self, request, pk):
        task = get_object_or_404(
            BoardTask.objects.filter(
                Q(board__project__created_by=request.user) | Q(board__project__invited_users=request.user)
            ).filter(
                Q(created_by=request.user) | Q(assigned_to=request.user)
            ).distinct().select_related('assigned_to'),
            pk=pk
        )

        assigned_user = task.assigned_to
        assigned_name = ''
        assigned_initial = ''
        if assigned_user:
            assigned_name = assigned_user.get_full_name() or assigned_user.username
            assigned_initial = assigned_name[:1].upper() if assigned_name else ''

        is_mine = bool(task.assigned_to_id == request.user.id)
        is_creator = bool(task.created_by_id == request.user.id)
        can_edit = _can_edit_task(request.user, task)

        return JsonResponse({
            'success': True,
            'task': {
                'id': task.id,
                'title': task.title or '',
                'description': task.description or '',
                'priority': task.priority,
                'status': task.status,
                'assigned_name': assigned_name,
                'assigned_initial': assigned_initial,
                'assigned_to_id': task.assigned_to_id,
                'due_date': task.get_due_date if task.due_date else '',
                'is_overdue': task.is_overdue,
                'is_mine': is_mine,
                'is_creator': is_creator,
                'can_edit': can_edit,
            }
        })


class TaskQuickDueDateUpdateView(LoginRequiredMixin, View):
    def post(self, request, task_id):
        task = get_object_or_404(
            BoardTask.objects.filter(
                Q(board__project__created_by=request.user) | Q(board__project__invited_users=request.user)
            ).filter(
                Q(created_by=request.user) | Q(assigned_to=request.user)
            ).distinct(),
            pk=task_id
        )

        raw_due_date = request.POST.get('due_date', '')

        try:
            task.due_date = _parse_jalali_input(raw_due_date)
            task.save(update_fields=['due_date'])
        except Exception:
            return JsonResponse({
                'success': False,
                'error': 'فرمت تاریخ نامعتبر است. نمونه صحیح: 1404/12/01'
            }, status=400)

        return JsonResponse({
            'success': True,
            'task': {
                'id': task.id,
                'due_date': task.get_due_date if task.due_date else '',
                'is_overdue': task.is_overdue,
            }
        })
