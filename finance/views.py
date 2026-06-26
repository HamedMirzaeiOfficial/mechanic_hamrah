from io import BytesIO
import mimetypes
import xlsxwriter
from django.core.exceptions import SuspiciousOperation
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.mixins import ContentCreatorAccessMixin
from django.urls import reverse
from django.views.generic import DetailView
from django.views.generic.edit import FormMixin
from accounts.mixins import *
from django.views import generic
from django.views import View
from django.http import JsonResponse
from .models import *
from .access import (
    assign_org_from_user,
    get_accounts_for_financial_entry_forms,
    get_accounts_queryset,
    get_financial_tags_queryset,
    get_preinvoice_projects_queryset,
    get_preinvoice_queryset,
    get_user_org,
)
from django.db.models import Q, Sum
from django.db import models
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect
from main.utils import export_excel, get_dict_of_model_fields
from django.contrib.messages.views import SuccessMessageMixin
from accounts.models import User
from django.contrib import messages
from sdo.models import Project
from .forms import *
from django.utils import timezone
from jalali_date import datetime2jalali
import jdatetime
import jdatetime as basejdatetime
from datetime import date, datetime, timedelta
from django.contrib.messages.views import SuccessMessageMixin
from django.forms import BaseModelForm
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.core.paginator import Paginator
import jdatetime as basejdatetime
from work.models import WorkTask
from django.utils import timezone

# ----------------------- Wallet List -----------------------
class WalletView(LoginRequiredMixin, SuccessMessageMixin, generic.ListView):
    template_name = 'finance/wallets/wallets.html'
    model = Wallet 
    context_object_name = "wallets"
    
    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        context["objects_count"] = self.get_queryset().count()
        context["all_users"] = User.objects.all()
        return context

    def get_queryset(self):
        queryset =  super().get_queryset()
        is_active = self.request.GET.get('is_active', None)
        search = self.request.GET.get('search', None)

        if is_active:
            queryset = queryset.filter(is_active=True).distinct()

        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(Q(user__username__icontains=search)|Q(user__first_name__icontains=search)|
                                           Q(user__last_name__icontains=search))

        return queryset


# ----------------------- Wallet Create -----------------------
class WalletCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = Wallet
    success_message = 'کیف پول جدید ایجاد گردید.'
    template_name = 'finance/wallets/wallets.html'
    fields = ['user', 'slug', 'balance', 'is_active']
    
    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        context["all_users"] = User.objects.all()
        return context
    
    def get_success_url(self) -> str:
        return reverse_lazy('finance:wallets')


# ----------------------- Wallet Detail -----------------------
class WalletDetailView(LoginRequiredMixin, SuccessMessageMixin, FormMixin, DetailView):
    template_name = "finance/wallets/wallet_detail.html"
    model = Wallet
    form_class = TransactionForm 
    # transaction create:
    def post(self, request, *args, **kwargs):
        form = self.get_form()
        wallet = self.get_object()
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.wallet = wallet
            transaction.save()
            messages.success(request, 'تراکنش با موفقیت ایجاد گردید.')
        else:
            messages.error(request, 'خطا در ایجاد تراکنش، لطفا فرم را درست تکمیل کنید.')

        return HttpResponseRedirect(reverse('finance:wallet_detail', kwargs={'slug': wallet.slug}))

    def get_object(self):
        return get_object_or_404(Wallet, slug=self.kwargs['slug'], is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["all_users"] = User.objects.all()
        context['cost_centers'] = CostCenter.objects.all()
        context['projects'] = Project.objects.all()
        return context


# ----------------------- Wallet Update -----------------------
class WalletUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = Wallet
    fields = ['user', 'slug', 'balance', 'is_active']
    success_message = 'به‌روزرسانی انجام گردید.'
    template_name = 'finance/wallets/wallet_detail.html'
    
    def get_success_url(self) -> str:
        return reverse_lazy('finance:wallet_detail', kwargs=self.kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        object = self.get_object()
        context["all_users"] = User.objects.all()
        context['wallet_user'] = object.user
        context['slug'] = object.slug
        context['balance'] = object.balance
        context['is_active'] = object.is_active
        return context
    
    def form_valid(self, form):
        user_id = self.request.POST.get('user', None)
        if user_id:
            selected_user = get_object_or_404(User, id=user_id)
            current_wallet_user = self.get_object().user

            if Wallet.objects.filter(user=selected_user).exists() and selected_user != current_wallet_user:
                messages.warning(self.request, "کاربر انتخاب شده دارای کیف پول است")
                return redirect(reverse('finance:wallet_detail', kwargs={'slug': self.kwargs['slug']}))

        return super().form_valid(form)
    

#------------------------ Delete Transaction ------------------------
class TransactionDeleteView(LoginRequiredMixin, SuccessMessageMixin, generic.DeleteView):
    model = Transaction
    success_message = "تراکنش با موفقیت حذف گردید"

    def get_success_url(self):
        # Assuming you have a 'wallet' ForeignKey in your Transaction model
        wallet_slug = self.object.wallet.slug
        return reverse_lazy('finance:wallet_detail', kwargs={'slug': wallet_slug})

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        success_url = self.get_success_url()
        messages.error(request, self.success_message)
        self.object.delete()
        return HttpResponseRedirect(success_url)
    
    
# ----------------------- Transaction Update -----------------------
class TransactionUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = Transaction
    form_class = TransactionForm
    success_message = 'به‌روزرسانی انجام گردید.'
    template_name = 'finance/wallets/wallet_detail.html'
    
    def get_success_url(self) -> str:
        slug = self.object.wallet.slug  # Use the correct field name
        return reverse_lazy('finance:wallet_detail', kwargs={'slug': slug})


# ----------------------- Cost Center List -----------------------
class CostCenterView(LoginRequiredMixin, SuccessMessageMixin, generic.ListView):
    template_name = 'finance/cost_centers/cost_centers.html'
    model = CostCenter 
    context_object_name = "cost_centers"
    
    def get_paginate_by(self, queryset):
        paginate_by = self.request.GET.get('paginate_by', None)
        if paginate_by and 0 < int(paginate_by) <= 100:
            return paginate_by
        return 10

    def get_context_data(self, **kwargs) :
        context = super().get_context_data(**kwargs)
        context["objects_count"] = self.get_queryset().count()
        return context

    def get_queryset(self):
        queryset =  super().get_queryset()
        search = self.request.GET.get('search', None)

        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(title__contains=search)

        return queryset


# ----------------------- Cost Center Create -----------------------
class CostCenterCreateView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    model = CostCenter
    success_message = 'مرکز هزینه جدید ایجاد گردید.'
    template_name = 'finance/cost_centers/cost_centers.html'
    fields = ['title', ]
    
    
    def get_success_url(self) -> str:
        return reverse_lazy('finance:cost_centers')
    

#------------------------ Delete Cost Center ------------------------
class CostCenterDeleteView(LoginRequiredMixin, SuccessMessageMixin, generic.DeleteView):
    model = CostCenter
    success_message = "مرکز هزینه با موفقیت حذف گردید"
    success_url = reverse_lazy('finance:cost_centers')

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        success_url = self.get_success_url()
        messages.error(request, self.success_message)
        self.object.delete()
        return HttpResponseRedirect(success_url)


# ----------------------- Cost Center Update -----------------------
class CostCenterUpdateView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = CostCenter
    form_class = CostCenterUpdateForm
    success_message = 'به‌روزرسانی انجام گردید.'
    template_name = 'finance/cost_centers/cost_centers.html'
    
    def get_success_url(self) -> str:
        return reverse_lazy('finance:cost_centers')


class WalletExportExcelView(LoginRequiredMixin, View):
    def get(self, request):
        view = WalletView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset().select_related('user')

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = ['شناسه', 'کاربر', 'نام کاربری', 'موجودی', 'وضعیت', 'تاریخ ایجاد', 'تاریخ ویرایش']
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, wallet in enumerate(qs, start=1):
            created_at_str = wallet.created_at.strftime('%Y-%m-%d %H:%M') if wallet.created_at else ''
            updated_at_str = wallet.updated_at.strftime('%Y-%m-%d %H:%M') if wallet.updated_at else ''
            row = [
                wallet.id,
                (wallet.user.get_full_name() or wallet.user.username) if wallet.user else '',
                wallet.user.username if wallet.user else '',
                wallet.balance if wallet.balance is not None else 0,
                'فعال' if wallet.is_active else 'غیرفعال',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="wallets_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class CostCenterExportExcelView(LoginRequiredMixin, View):
    def get(self, request):
        view = CostCenterView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset()

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = ['شناسه', 'عنوان', 'تاریخ ایجاد', 'تاریخ ویرایش']
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, center in enumerate(qs, start=1):
            created_at_str = center.created_at.strftime('%Y-%m-%d %H:%M') if center.created_at else ''
            updated_at_str = center.updated_at.strftime('%Y-%m-%d %H:%M') if center.updated_at else ''
            row = [center.id, center.title or '', created_at_str, updated_at_str]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="cost_centers_{today}.xlsx"'
        response.write(output.getvalue())
        return response


# ------------------- Wallet List and Transaction List Views for admin -------------------
class WalletTransactionAdminView(LoginRequiredMixin, generic.ListView):
    template_name = "finance/admin/wallets_admin.html"
    model = Wallet
    context_object_name = "wallets"

    def get_template_names(self):
        # Check if request is an AJAX request
        is_ajax = self.request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'

        if is_ajax:
            # Return a different template name for AJAX requests
            return ['finance/admin/wallet_card.html']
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
        context['all_users'] = User.objects.all()
        context["objects_count"] = self.get_queryset().count()
        filtering = False
        transaction_status = self.request.GET.get('transaction_status', None)
        filtering_input = self.request.GET.get('filtering', None)

        if filtering_input:
            filtering = True

        context["filtering"] = filtering
        return context

    def get_queryset(self):
        queryset =  super().get_queryset()
        user = self.request.user
        transaction_status = self.request.GET.get('transaction_status', None)
        filtering_input = self.request.GET.get('filtering', None)
        search = self.request.GET.get('search', None)

      
        if search:
            if search.isdigit():
                queryset = queryset.filter(Q(pk=int(search)))
            else:
                queryset = queryset.filter(Q(title__icontains=search))
        return queryset


# ==================== Financial Entries ====================


def _user_can_manage_financial_entry(user, entry):
    return bool(
        entry.created_by_id == user.id
        or getattr(user, 'is_super_admin', False)
        or getattr(user, 'is_main_manager', False)
    )


def _financial_entry_attachment_is_image(attachment):
    name = attachment.file.name if getattr(attachment, 'file', None) else ''
    ct, _ = mimetypes.guess_type(name)
    return bool(ct and str(ct).startswith('image/'))


def _serialize_financial_entry_attachment(request, entry, attachment):
    user = request.user
    can_delete = bool(
        getattr(user, 'is_super_admin', False)
        or getattr(user, 'is_main_manager', False)
        or entry.created_by_id == user.id
        or (attachment.user_id and attachment.user_id == user.id)
    )
    return {
        'id': attachment.pk,
        'file_url': attachment.file.url if attachment.file else '',
        'file_name': attachment.get_filename() if hasattr(attachment, 'get_filename') else '',
        'description': attachment.description or '',
        'created_at_display': attachment.get_created_at(),
        'is_image': _financial_entry_attachment_is_image(attachment),
        'can_delete': can_delete,
        'delete_url': reverse(
            'finance:financial-entry-attachment-delete-ajax',
            kwargs={'entry_id': entry.pk, 'attachment_id': attachment.pk},
        ),
    }


class FinancialEntryAttachmentCreateAjaxView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def post(self, request, entry_id):
        try:
            return self._post_attachment_upload(request, entry_id)
        except SuspiciousOperation as exc:
            return JsonResponse(
                {
                    'ok': False,
                    'message': str(exc) or 'حجم درخواست یا فایل بیش از حد مجاز است.',
                },
                status=400,
            )

    def _post_attachment_upload(self, request, entry_id):
        entry = get_object_or_404(FinancialEntry, pk=entry_id)
        user = request.user
        if not _user_can_manage_financial_entry(user, entry):
            return JsonResponse({'message': 'عدم دسترسی'}, status=403)

        description = request.POST.get('description') or request.POST.get('attachment_description') or ''

        files = request.FILES.getlist('file')
        if not files:
            files = request.FILES.getlist('files')

        if not files:
            return JsonResponse({'message': 'فایل انتخاب نشده است'}, status=400)

        def _format_size(size):
            try:
                size = float(size)
            except Exception:
                return ''
            for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if size < 1024:
                    if unit == 'B':
                        return f'{int(size)} {unit}'
                    return f'{size:.0f} {unit}'
                size /= 1024
            return f'{size:.0f} TB'

        attachments_payload = []
        for uploaded_file in files:
            attachment = FinancialEntryAttachment(
                entry=entry,
                file=uploaded_file,
                description=description,
                user=user,
            )
            try:
                attachment.full_clean()
                attachment.save()
            except Exception as e:
                return JsonResponse({'message': str(e)}, status=400)

            attachments_payload.append(
                {
                    'id': attachment.pk,
                    'file_url': attachment.file.url if attachment.file else '',
                    'file_name': attachment.get_filename() if hasattr(attachment, 'get_filename') else '',
                    'file_size_display': _format_size(getattr(uploaded_file, 'size', '')),
                    'description': attachment.description or '',
                    'created_at_display': attachment.get_created_at(),
                    'is_image': _financial_entry_attachment_is_image(attachment),
                    'can_delete': (
                        getattr(user, 'is_super_admin', False)
                        or getattr(user, 'is_main_manager', False)
                        or entry.created_by_id == user.id
                        or attachment.user_id == user.id
                    ),
                    'delete_url': reverse(
                        'finance:financial-entry-attachment-delete-ajax',
                        kwargs={'entry_id': entry.pk, 'attachment_id': attachment.pk},
                    ),
                }
            )

        return JsonResponse(
            {
                'ok': True,
                'attachments': attachments_payload,
                'attachments_count': entry.attachments.count(),
            }
        )


class FinancialEntryAttachmentDeleteAjaxView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def post(self, request, entry_id, attachment_id):
        try:
            return self._post_delete_attachment(request, entry_id, attachment_id)
        except SuspiciousOperation as exc:
            return JsonResponse(
                {'ok': False, 'message': str(exc) or 'درخواست نامعتبر است.'},
                status=400,
            )
        except Exception as exc:
            return JsonResponse(
                {'ok': False, 'message': str(exc) or 'خطا در حذف پیوست'},
                status=500,
            )

    def _post_delete_attachment(self, request, entry_id, attachment_id):
        entry = FinancialEntry.objects.filter(pk=entry_id).first()
        if not entry:
            return JsonResponse({'ok': False, 'message': 'رکورد مالی یافت نشد.'}, status=404)

        user = request.user
        attachment = FinancialEntryAttachment.objects.filter(pk=attachment_id, entry=entry).first()
        if not attachment:
            return JsonResponse({'ok': False, 'message': 'پیوست یافت نشد.'}, status=404)

        can_delete = (
            user.is_superuser
            or getattr(user, 'is_super_admin', False)
            or getattr(user, 'is_main_manager', False)
            or entry.created_by_id == user.id
            or (attachment.user_id and attachment.user_id == user.id)
        )
        if not can_delete:
            return JsonResponse({'ok': False, 'message': 'عدم دسترسی'}, status=403)

        attachment.delete()
        return JsonResponse({'ok': True, 'attachments_count': entry.attachments.count()})


def _get_financial_entry_projects_queryset(user):
    user_org = getattr(user, 'org', None)
    qs = Project.objects.filter(is_active=True)

    if user.is_superuser and not user_org:
        return qs

    if not user_org:
        return Project.objects.none()

    qs = qs.filter(created_by__org=user_org)

    if user.is_superuser or user.is_main_manager:
        return qs

    is_project_manager = qs.filter(created_by=user).exists()
    if is_project_manager:
        return qs.filter(Q(created_by=user) | Q(invited_users=user)).distinct()

    return qs.filter(invited_users=user).distinct()


def _get_financial_entry_base_queryset(user):
    if not getattr(user, 'org', None) and not user.is_superuser:
        return FinancialEntry.objects.none()

    qs = FinancialEntry.objects.select_related(
        'project',
        'project__created_by',
        'created_by',
        'project_manager',
        'account',
        'to_account',
    ).prefetch_related('labels', 'attachments')

    if user.is_superuser:
        if getattr(user, 'org', None):
            return qs.filter(project__created_by__org=user.org)
        return qs

    if user.is_main_manager:
        return qs.filter(project__created_by__org=user.org)

    is_project_manager = Project.objects.filter(
        is_active=True,
        created_by=user,
        created_by__org=user.org,
    ).exists()
    if is_project_manager:
        return qs.filter(
            project__created_by__org=user.org
        ).filter(
            Q(project__created_by=user) | Q(created_by=user, project__invited_users=user)
        ).distinct()

    return qs.filter(
        project__created_by__org=user.org,
        created_by=user,
    ).distinct()


class FinancialEntryListView(LoginRequiredMixin, ContentCreatorAccessMixin, generic.ListView):
    model = FinancialEntry
    template_name = 'finance/financial_entries/list.html'
    context_object_name = 'entries'
    paginate_by = 10

    def _get_current_jalali_month_bounds(self):
        today_jalali = jdatetime.date.today()
        start_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
        if today_jalali.month == 12:
            next_month_start_jalali = jdatetime.date(today_jalali.year + 1, 1, 1)
        else:
            next_month_start_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1)
        end_jalali = next_month_start_jalali - timedelta(days=1)
        return start_jalali, end_jalali

    def _jalali_date_to_string(self, jalali_date):
        return f'{jalali_date.year:04d}/{jalali_date.month:02d}/{jalali_date.day:02d}'

    def get(self, request, **kwargs):
        # Check if it's an AJAX request
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        page_param = request.GET.get('page', None)
        if page_param is not None:
            queryset = self.get_queryset()
            paginator = Paginator(queryset, self.paginate_by)
            if paginator.num_pages == 0:
                params = request.GET.copy()
                params.pop('page', None)
                url = request.path
                if params:
                    url = f"{url}?{params.urlencode()}"
                if is_ajax:
                    return JsonResponse({'html': '', 'pagination': '', 'count': 0})
                return HttpResponseRedirect(url)
            try:
                requested_page = int(page_param)
            except (TypeError, ValueError):
                requested_page = 1
            if requested_page < 1:
                requested_page = 1
            if requested_page > paginator.num_pages:
                params = request.GET.copy()
                params['page'] = paginator.num_pages
                if is_ajax:
                    request.GET = params
                else:
                    return HttpResponseRedirect(f"{request.path}?{params.urlencode()}")
        
        response = super().get(request, **kwargs)
        
        # If AJAX request, return JSON with HTML content
        if is_ajax:
            from django.template.loader import render_to_string
            context = self.get_context_data()
            entries_html = render_to_string('finance/financial_entries/entries_list.html', {
                'entries': context['entries'],
                'request': request
            }, request=request)
            summary_html = render_to_string('finance/financial_entries/summary_bar.html', {
                'total_filtered_positive': context.get('total_filtered_positive', 0),
                'total_filtered_negative': context.get('total_filtered_negative', 0),
                'total_filtered_net': context.get('total_filtered_net', 0),
                'pm_approved_positive': context.get('pm_approved_positive', 0),
                'pm_approved_negative': context.get('pm_approved_negative', 0),
                'pm_approved_net': context.get('pm_approved_net', 0),
                'admin_approved_positive': context.get('admin_approved_positive', 0),
                'admin_approved_negative': context.get('admin_approved_negative', 0),
                'admin_approved_net': context.get('admin_approved_net', 0),
            }, request=request)
            
            # Render delete modals for superusers
            modals_html = ''
            if request.user.is_superuser or request.user.is_content_creator:
                try:
                    modals_html = render_to_string('finance/financial_entries/delete_modals.html', {
                        'entries': context['entries'],
                        'request': request
                    }, request=request)
                except Exception as e:
                    import traceback
                    traceback.print_exc()
            
            # Try to find pagination template
            pagination_html = ''
            try:
                page_obj = context.get('page_obj')
                if page_obj and hasattr(page_obj, 'paginator'):
                    paginator = page_obj.paginator
                    # Always show pagination if there's more than one page
                    if paginator.num_pages > 1:
                        pagination_html = render_to_string('includes/pagination.html', {
                            'page_obj': page_obj,
                            'is_paginated': True,
                            'paginator': paginator,
                            'request': request
                        }, request=request)
            except Exception as e:
                import traceback
                traceback.print_exc()
            
            return JsonResponse({
                'html': entries_html,
                'summary': summary_html,
                'modals': modals_html,
                'pagination': pagination_html,
                'count': context.get('objects_count', 0)
            })
        
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = getattr(user, 'org', None)
        url_params = self.request.GET.dict()
        context['url_params'] = url_params
        default_start_jalali, default_end_jalali = self._get_current_jalali_month_bounds()
        default_month_date_from = self._jalali_date_to_string(default_start_jalali)
        default_month_date_to = self._jalali_date_to_string(default_end_jalali)
        context["default_date_from"] = default_start_jalali
        context["default_date_to"] = default_end_jalali
        context["default_month_date_from"] = default_month_date_from
        context["default_month_date_to"] = default_month_date_to
        context["selected_date_from"] = self.request.GET.get('date_from') or default_month_date_from
        context["selected_date_to"] = self.request.GET.get('date_to') or default_month_date_to
        
        if user_org or user.is_superuser:
            accessible_projects = _get_financial_entry_projects_queryset(user)
            context['all_tags'] = get_financial_tags_queryset(user)
            context['all_accounts'] = get_accounts_for_financial_entry_forms(self.request.user)
            context["all_projects"] = accessible_projects
            context["all_projects_for_filter"] = accessible_projects
            
            context["objects_count"] = self.get_queryset().count()
            original_get_params = self.request.GET
            summary_params = self.request.GET.copy()
            summary_params.pop('pm_status', None)
            summary_params.pop('admin_status', None)
            self.request.GET = summary_params
            try:
                summary_qs = self.get_queryset()
            finally:
                self.request.GET = original_get_params

            totals = summary_qs.aggregate(
                total_positive=Sum('amount', filter=Q(entry_type='income')),
                total_negative=Sum('amount', filter=Q(entry_type='expense')),
                pm_approved_positive=Sum('amount', filter=Q(entry_type='income', pm_status='approved')),
                pm_approved_negative=Sum('amount', filter=Q(entry_type='expense', pm_status='approved')),
                admin_approved_positive=Sum('amount', filter=Q(entry_type='income', admin_status='approved')),
                admin_approved_negative=Sum('amount', filter=Q(entry_type='expense', admin_status='approved')),
            )
            total_positive = totals.get('total_positive') or 0
            total_negative = totals.get('total_negative') or 0
            context["total_filtered_positive"] = total_positive
            context["total_filtered_negative"] = total_negative
            context["total_filtered_net"] = total_positive - total_negative
            context["pm_approved_positive"] = totals.get('pm_approved_positive') or 0
            context["pm_approved_negative"] = totals.get('pm_approved_negative') or 0
            context["pm_approved_net"] = context["pm_approved_positive"] - context["pm_approved_negative"]
            context["admin_approved_positive"] = totals.get('admin_approved_positive') or 0
            context["admin_approved_negative"] = totals.get('admin_approved_negative') or 0
            context["admin_approved_net"] = context["admin_approved_positive"] - context["admin_approved_negative"]
            
            # Count pending approvals based on user role
            approval_scope = _get_financial_entry_base_queryset(user)
            if user.is_superuser and not user_org:
                context["pm_waiting_approval_count"] = approval_scope.filter(
                    pm_status__in=['open', 'pending']
                ).count()
                context["admin_waiting_approval_count"] = approval_scope.filter(
                    pm_status='approved',
                    admin_status__in=['open', 'pending']
                ).count()
            else:
                is_project_manager = _get_financial_entry_projects_queryset(user).filter(created_by=user).exists()

                if is_project_manager:
                    context["pm_waiting_approval_count"] = approval_scope.filter(
                        project__created_by=user,
                        pm_status__in=['open', 'pending']
                    ).count()
                    context["admin_waiting_approval_count"] = approval_scope.filter(
                        pm_status='approved',
                        admin_status__in=['open', 'pending']
                    ).count()
                elif user.is_main_manager:
                    context["admin_waiting_approval_count"] = approval_scope.filter(
                        pm_status='approved',
                        admin_status__in=['open', 'pending']
                    ).count()
                    context["pm_waiting_approval_count"] = 0
                else:
                    context["pm_waiting_approval_count"] = 0
                    context["admin_waiting_approval_count"] = 0
        else:
            context["all_projects"] = Project.objects.none()
            context["all_projects_for_filter"] = Project.objects.none()
            context['all_tags'] = FinancialTag.objects.none()
            context['all_accounts'] = get_accounts_for_financial_entry_forms(self.request.user)
            context["objects_count"] = 0
            context["pm_waiting_approval_count"] = 0
            context["admin_waiting_approval_count"] = 0
            context["total_filtered_positive"] = 0
            context["total_filtered_negative"] = 0
            context["total_filtered_net"] = 0
            context["pm_approved_positive"] = 0
            context["pm_approved_negative"] = 0
            context["pm_approved_net"] = 0
            context["admin_approved_positive"] = 0
            context["admin_approved_negative"] = 0
            context["admin_approved_net"] = 0
        
        # Note: negative_projects calculation removed from list view for performance
        # This calculation is only done in the dashboard view where it's needed
        context["negative_projects"] = []
        
        # Get project financial status from pre-calculated model (fast)
        entries = context.get('entries', [])
        if entries and user_org:
            project_ids = list(set([entry.project_id for entry in entries if hasattr(entry, 'project_id')]))
            
            if project_ids:
                # Get pre-calculated financial status from ProjectFinancialStatus model
                from finance.models import ProjectFinancialStatus
                project_statuses = ProjectFinancialStatus.objects.filter(
                    project_id__in=project_ids
                ).select_related('project').values('project_id', 'is_negative', 'net')
                
                # Create a dictionary for quick lookup
                project_status = {status['project_id']: {
                    'is_negative': status['is_negative'],
                    'net': status['net']
                } for status in project_statuses}
                
                # Add status to each entry
                for entry in entries:
                    if hasattr(entry, 'project_id') and entry.project_id in project_status:
                        entry.project_is_negative = project_status[entry.project_id]['is_negative']
                    else:
                        entry.project_is_negative = None
                
                context['project_status'] = project_status
            else:
                context['project_status'] = {}
        else:
            context['project_status'] = {}
        
        return context
    
    def get_queryset(self):
        user = self.request.user
        qs = _get_financial_entry_base_queryset(user)
        
        # Filters
        project = self.request.GET.get('project', None)
        entry_type = self.request.GET.get('entry_type', None)
        tag = self.request.GET.get('tag', None)
        account = self.request.GET.get('account', None)
        to_account = self.request.GET.get('to_account', None)
        pm_status = self.request.GET.get('pm_status', None)
        pm_status_waiting_for_me = self.request.GET.get('pm_status_waiting_for_me', None)
        admin_status = self.request.GET.get('admin_status', None)
        date_from = self.request.GET.get('date_from', None)
        date_to = self.request.GET.get('date_to', None)
        search = self.request.GET.get('search', None)
        without_date_filter = self.request.GET.get('without_date_filter', None)

        
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search))
        
        if project:
            qs = qs.filter(project__id=int(project))
        
        if entry_type:
            qs = qs.filter(entry_type=entry_type)
        
        if tag:
            qs = qs.filter(labels__id=int(tag))
        if account:
            try:
                qs = qs.filter(account_id=int(account))
            except (ValueError, TypeError):
                pass
        
        if to_account:
            try:
                qs = qs.filter(to_account_id=int(to_account))
            except (ValueError, TypeError):
                pass

        if pm_status:
            qs = qs.filter(pm_status=pm_status)

        if pm_status_waiting_for_me:
            qs = qs.filter(pm_status='open').filter(project_manager=self.request.user)
        
        if admin_status:
            qs = qs.filter(admin_status=admin_status)
        
        # Date filter: default to current Jalali month when none is provided
        if not date_from and not date_to and without_date_filter != '1':
            default_start_jalali, default_end_jalali = self._get_current_jalali_month_bounds()
            qs = qs.filter(date__gte=default_start_jalali, date__lte=default_end_jalali)

        # Apply explicit date filters when provided
        if date_from:
                try:
                    date_from_parts = date_from.split('/')
                    if len(date_from_parts) == 3:
                        year = int(date_from_parts[0])
                        month = int(date_from_parts[1])
                        day = int(date_from_parts[2])
                        date_from_jalali = basejdatetime.date(year, month, day)
                        qs = qs.filter(date__gte=date_from_jalali)
                except (ValueError, IndexError, AttributeError):
                    pass
        
        if date_to:
                try:
                    date_to_parts = date_to.split('/')
                    if len(date_to_parts) == 3:
                        year = int(date_to_parts[0])
                        month = int(date_to_parts[1])
                        day = int(date_to_parts[2])
                        date_to_jalali = basejdatetime.date(year, month, day)
                        qs = qs.filter(date__lte=date_to_jalali)
                except (ValueError, IndexError, AttributeError):
                    pass
        
        # Ordering
        order_by = self.request.GET.get('order_by', None)
        order_direction = self.request.GET.get('order_direction', 'desc')
        valid_order_fields = ['date', 'amount', 'created_at', 'title', 'entry_type']
        
        if order_by and order_by in valid_order_fields:
            if order_direction == 'desc':
                order_by = '-' + order_by
            qs = qs.order_by(order_by)
        else:
            # Default ordering by date (newest first), handle None dates
            qs = qs.order_by('-date', '-created_at').order_by('-created_at')
        
        return qs


class FinancialEntryCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.CreateView):
    model = FinancialEntry
    form_class = FinancialEntryForm
    template_name = 'finance/financial_entries/list.html'
    success_message = 'ورودی مالی جدید ثبت شد'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if getattr(user, 'org', None) or user.is_superuser:
            context["all_projects"] = _get_financial_entry_projects_queryset(user)
            context['all_tags'] = get_financial_tags_queryset(user)
            context['all_accounts'] = get_accounts_for_financial_entry_forms(self.request.user)
        # Always pass form to context for error display
        context['form'] = self.get_form()
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['project'].queryset = _get_financial_entry_projects_queryset(self.request.user)
        form.fields['labels'].queryset = get_financial_tags_queryset(self.request.user)
        form.fields['account'].queryset = get_accounts_for_financial_entry_forms(self.request.user)
        form.fields['to_account'].queryset = get_accounts_for_financial_entry_forms(self.request.user)
        return form

    def form_invalid(self, form):
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            messages_list = []
            for field, error_list in form.errors.items():
                for err in error_list:
                    messages_list.append(str(err) if field == '__all__' else f'{field}: {err}')
            return JsonResponse({'ok': False, 'errors': messages_list}, status=400)
        return super().form_invalid(form)
    
    def get_success_url(self):
        base_url = reverse('finance:financial-entries')
        query = self.request.GET.urlencode()
        return f"{base_url}?{query}" if query else base_url
    
    def form_valid(self, form):
        try:
            instance = form.instance
            user = self.request.user
            instance.created_by = user
            
            # Date is already converted in form.clean_date()
            # Amount is already cleaned in form.clean_amount()
            
            project = form.cleaned_data.get('project')
            if project:
                instance.project_manager = project.created_by
                instance.awaiting_approval_user = project.created_by
            
            # Validate labels before saving
            labels = form.cleaned_data.get('labels')
            if not labels:
                form.add_error('labels', 'لطفا حداقل یک تگ انتخاب کنید')
                return self.form_invalid(form)
            
            # Save the instance
            instance.save()
            instance.labels.set(labels)
            
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse(
                    {
                        'ok': True,
                        'message': str(self.success_message),
                        'entry_id': instance.pk,
                    }
                )

            messages.success(self.request, self.success_message)
            return redirect(self.get_success_url())
        except Exception as e:
            # Catch any unexpected errors
            if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'ok': False, 'errors': [f'خطا در ایجاد رکورد مالی: {str(e)}']}, status=400)
            messages.error(self.request, f'خطا در ایجاد رکورد مالی: {str(e)}')
            return self.form_invalid(form)


class FinancialEntryDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    """Delete financial entry - superusers/managers/content creators"""
    
    def post(self, request, *args, **kwargs):
        # UI هم برای superuser و هم برای content creator مودال حذف را نشان می‌دهد.
        # پس برای جلوگیری از 403 اشتباه، مجوز حذف را هم‌راستا می‌کنیم.
        if not (
            request.user.is_superuser
            or request.user.is_content_creator
        ):
            return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
        
        try:
            entry = FinancialEntry.objects.get(pk=kwargs['pk'])
            entry_id = entry.pk
            entry.delete()
            return JsonResponse({
                'success': True,
                'message': 'ورودی مالی با موفقیت حذف شد',
                'entry_id': entry_id
            })
        except FinancialEntry.DoesNotExist:
            return JsonResponse({'error': 'ورودی مالی یافت نشد'}, status=404)
        except Exception as e:
            return JsonResponse({'error': f'خطا در حذف: {str(e)}'}, status=500)


class FinancialEntryUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = FinancialEntry
    form_class = FinancialEntryForm
    template_name = 'finance/financial_entries/list.html'
    success_message = 'ورودی مالی ویرایش شد'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if getattr(user, 'org', None) or user.is_superuser:
            context["all_projects"] = _get_financial_entry_projects_queryset(user)
            context['all_tags'] = get_financial_tags_queryset(user)
            context['all_accounts'] = get_accounts_for_financial_entry_forms(self.request.user)
        # Always pass form to context for error display
        context['form'] = self.get_form()
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['project'].queryset = _get_financial_entry_projects_queryset(self.request.user)
        form.fields['labels'].queryset = get_financial_tags_queryset(self.request.user)
        form.fields['account'].queryset = get_accounts_for_financial_entry_forms(self.request.user)
        form.fields['to_account'].queryset = get_accounts_for_financial_entry_forms(self.request.user)
        return form
    
    def get_success_url(self):
        base_url = reverse('finance:financial-entries')
        query = self.request.GET.urlencode()
        return f"{base_url}?{query}" if query else base_url
    
    def form_valid(self, form):
        try:
            instance = form.instance
            # Date is already converted in form.clean_date()
            # Amount is already cleaned in form.clean_amount()
            
            # Handle project change - update project_manager if project changed
            project = form.cleaned_data.get('project')
            if project and instance.project != project:
                instance.project_manager = project.created_by
                instance.awaiting_approval_user = project.created_by
                # Reset approval statuses when project changes
                instance.pm_status = 'open'
                instance.admin_status = 'open'
            
            # Validate labels before saving
            labels = form.cleaned_data.get('labels')
            if not labels:
                form.add_error('labels', 'لطفا حداقل یک تگ انتخاب کنید')
                return self.form_invalid(form)
            
            # Save the instance
            instance.save()
            instance.labels.set(labels)
            
            messages.success(self.request, self.success_message)
            return redirect(self.get_success_url())
        except Exception as e:
            # Catch any unexpected errors
            messages.error(self.request, f'خطا در ویرایش رکورد مالی: {str(e)}')
            return self.form_invalid(form)


class FinancialEntryGetDataView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    """View to get entry data as JSON for edit modal"""
    def get(self, request, pk):
        try:
            entry = FinancialEntry.objects.prefetch_related('attachments', 'attachments__user').get(pk=pk)
            # Check permission - user should be able to edit their own entries or be admin
            if entry.created_by != request.user and not request.user.is_super_admin and not request.user.is_main_manager:
                return JsonResponse({'error': 'شما دسترسی به این رکورد ندارید'}, status=403)
            
            # Get selected label IDs
            label_ids = list(entry.labels.values_list('id', flat=True))
            
            # Convert date to Jalali format
            # jDateField stores as gregorian in DB but when accessed, it's a jdatetime.date object
            # So we can format it directly without conversion
            try:
                if entry.date:
                    # Check if it's a jdatetime.date object (has togregorian method)
                    if hasattr(entry.date, 'togregorian'):
                        # It's already a jdatetime.date, format directly
                        date_shamsi = entry.date.strftime("%Y/%m/%d")
                    else:
                        # It's a gregorian date, convert using the model method
                        date_shamsi = entry.get_date_shamsi() or ''
                else:
                    date_shamsi = ''
            except Exception as e:
                # Fallback: use get_date_shamsi method
                try:
                    date_shamsi = entry.get_date_shamsi() or ''
                except:
                    date_shamsi = ''
            
            attachments_payload = [
                _serialize_financial_entry_attachment(request, entry, att)
                for att in entry.attachments.all()
            ]

            return JsonResponse({
                'id': entry.id,
                'title': entry.title,
                'project_id': entry.project.id,
                'entry_type': entry.entry_type,
                'official_type': entry.official_type,
                'invoice_number': entry.invoice_number or '',
                'amount': entry.amount,
                'date': date_shamsi or '',
                'description': entry.description or '',
                'labels': label_ids,
                'account_id': entry.account.id if entry.account else None,
                'to_account_id': entry.to_account.id if entry.to_account else None,
                'attachments': attachments_payload,
                'attachments_count': len(attachments_payload),
            })
        except FinancialEntry.DoesNotExist:
            return JsonResponse({'error': 'رکورد یافت نشد'}, status=404)
        except Exception as e:
            import traceback
            return JsonResponse({'error': f'خطا: {str(e)}'}, status=500)


class FinancialEntryDetailView(LoginRequiredMixin, ContentCreatorAccessMixin, generic.DetailView):
    model = FinancialEntry
    template_name = 'finance/financial_entries/detail.html'
    context_object_name = 'entry'


class FinancialEntryUpdateAjaxView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def post(self, request, pk):
        try:
            user = request.user
            instance = FinancialEntry.objects.get(id=pk)
            field_name = request.POST.get('field_name')
            field_value = request.POST.get('field_value')
            admin_description = request.POST.get('admin_description', None)
            
            if admin_description:
                instance.admin_description = admin_description
            
            if field_name == 'pm_status':
                # Check if user is the project manager of this entry's project
                if instance.project.created_by != user:
                    return JsonResponse({'message': 'نیازمند دسترسی مدیرپروژه'}, status=400)
                instance.pm_status_updated_at = timezone.now()
            
            if field_name == 'admin_status':
                if not user.is_main_manager:
                    return JsonResponse({'message': 'نیازمند دسترسی مدیر کل'}, status=400)
                # Main manager can only approve admin_status if pm_status is already approved
                if field_value == 'approved' and instance.pm_status != 'approved':
                    return JsonResponse({'message': 'ابتدا باید مدیر پروژه این رکورد را تایید کند'}, status=400)
                instance.admin_status_updated_at = timezone.now()
            
            if field_name == 'date':
                field_value = field_value.split('/')
                year = int(field_value[0])
                month = int(field_value[1])
                day = int(field_value[2])
                field_value = basejdatetime.date(year, month, day).togregorian()
            
            setattr(instance, field_name, field_value)
            instance.save()
            instance.refresh_from_db()
            
            # Calculate pending approval counts
            response_data = {
                'message': 'تغییرات ثبت شد',
                'pm_status': instance.pm_status,
                'admin_status': instance.admin_status
            }
            
            # If PM status was changed, calculate PM pending count - optimize with only('id')
            if field_name == 'pm_status':
                pm_pending_count = FinancialEntry.objects.filter(
                    project__created_by__org=user.org,
                    project__created_by=user,
                    pm_status__in=['open', 'pending']
                ).only('id').count()
                response_data['pm_pending_count'] = pm_pending_count
                
                # If user is also main manager, also calculate admin pending count
                if user.is_main_manager:
                    admin_pending_count = FinancialEntry.objects.filter(
                        project__created_by__org=user.org,
                        pm_status='approved',
                        admin_status__in=['open', 'pending']
                    ).only('id').count()
                    response_data['admin_pending_count'] = admin_pending_count
            
            # If admin status was changed, calculate admin pending count - optimize with only('id')
            if field_name == 'admin_status':
                admin_pending_count = FinancialEntry.objects.filter(
                    project__created_by__org=user.org,
                    pm_status='approved',
                    admin_status__in=['open', 'pending']
                ).only('id').count()
                response_data['admin_pending_count'] = admin_pending_count
                
                # If user is also project manager, also calculate PM pending count
                is_project_manager = Project.objects.filter(created_by=user).exists()
                if is_project_manager:
                    pm_pending_count = FinancialEntry.objects.filter(
                        project__created_by__org=user.org,
                        project__created_by=user,
                        pm_status__in=['open', 'pending']
                    ).only('id').count()
                    response_data['pm_pending_count'] = pm_pending_count
            
            return JsonResponse(response_data)
        except Exception as e:
            return JsonResponse({'message': str(e)}, status=500)


# ==================== Financial Tags ====================
class FinancialTagListView(LoginRequiredMixin, generic.ListView):
    template_name = 'finance/financial_tags/list.html'
    context_object_name = 'tags'
    model = FinancialTag
    
    def get_queryset(self):
        qs = get_financial_tags_queryset(self.request.user)
        search = self.request.GET.get('search', None)
        if search:
            qs = qs.filter(title__icontains=search)
        return qs.order_by('title')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add empty form for modal (only if not POST)
        if self.request.method != 'POST':
            from django.forms import modelform_factory
            FinancialTagForm = modelform_factory(FinancialTag, fields=('title', 'bg_color', 'text_color'))
            context['form'] = FinancialTagForm()
        return context


class FinancialTagExportExcelView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def get(self, request):
        view = FinancialTagListView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset().select_related('org')

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = ['شناسه', 'عنوان', 'سازمان', 'رنگ پس‌زمینه', 'رنگ متن', 'تاریخ ایجاد', 'تاریخ ویرایش']
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, tag in enumerate(qs, start=1):
            created_at_str = tag.created_at.strftime('%Y-%m-%d %H:%M') if tag.created_at else ''
            updated_at_str = tag.updated_at.strftime('%Y-%m-%d %H:%M') if tag.updated_at else ''
            row = [
                tag.id,
                tag.title or '',
                str(tag.org) if tag.org else '',
                tag.bg_color or '',
                tag.text_color or '',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="financial_tags_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class FinancialTagCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'finance/financial_tags/list.html'
    model = FinancialTag
    fields = ('title', 'bg_color', 'text_color')
    success_message = 'تگ مالی جدید ایجاد شد'
    success_url = reverse_lazy('finance:financial-tags')
    
    def form_valid(self, form):
        user = self.request.user
        if not get_user_org(user) and not user.is_superuser:
            form.add_error(None, 'سازمان کاربر مشخص نیست.')
            return self.form_invalid(form)
        assign_org_from_user(form.instance, user)
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['tags'] = get_financial_tags_queryset(self.request.user)
        return context


class FinancialTagUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'finance/financial_tags/list.html'
    model = FinancialTag
    fields = ('title', 'bg_color', 'text_color')
    success_message = 'تگ مالی به‌روزرسانی شد'
    success_url = reverse_lazy('finance:financial-tags')

    def get_queryset(self):
        return get_financial_tags_queryset(self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['tags'] = get_financial_tags_queryset(self.request.user)
        return context


class FinancialTagDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, View):
    model = FinancialTag
    success_message = 'تگ مالی حذف گردید'
    
    def post(self, request, *args, **kwargs):
        try:
            tag = get_financial_tags_queryset(request.user).get(pk=kwargs['pk'])
            tag.delete()
            messages.success(request, self.success_message)
        except FinancialTag.DoesNotExist:
            messages.error(request, 'تگ مورد نظر یافت نشد')
        except Exception as e:
            messages.error(request, f'خطا در حذف تگ: {str(e)}')
        
        return redirect('finance:financial-tags')
    
    def get(self, request, *args, **kwargs):
        # Redirect GET requests to list page (since we use modal for confirmation)
        return redirect('finance:financial-tags')


# ==================== Financial Accounts (حساب‌ها و تنخواه گردان‌ها) ====================
class FinancialAccountListView(LoginRequiredMixin, ContentCreatorAccessMixin, generic.ListView):
    template_name = 'finance/financial_accounts/list.html'
    context_object_name = 'accounts'
    model = FinancialAccount
    paginate_by = 10

    def get(self, request, **kwargs):
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        response = super().get(request, **kwargs)
        if is_ajax:
            context = self.get_context_data()
            html_content = render(
                request,
                'finance/financial_accounts/account_cards.html',
                {'accounts': context['accounts']}
            ).content.decode('utf-8')
            page_obj = context.get('page_obj')
            count = page_obj.paginator.count if page_obj and hasattr(page_obj, 'paginator') else 0
            pagination_html = ''
            if page_obj and hasattr(page_obj, 'paginator') and page_obj.paginator.num_pages > 1:
                pagination_html = render(
                    request,
                    'finance/financial_accounts/pagination.html',
                    {'page_obj': page_obj, 'pagination_base_query': context.get('pagination_base_query', '')}
                ).content.decode('utf-8')
            edit_modals = render(
                request,
                'finance/financial_accounts/account_edit_modals.html',
                {'accounts': context['accounts'], 'form': context['form']}
            ).content.decode('utf-8')
            delete_modals = render(
                request,
                'finance/financial_accounts/account_delete_modals.html',
                {'accounts': context['accounts']}
            ).content.decode('utf-8')
            return JsonResponse({
                'html': html_content,
                'count': count,
                'pagination': pagination_html,
                'modals': edit_modals + delete_modals
            })
        return response

    def get_queryset(self):
        qs = get_accounts_queryset(self.request.user)
        search = self.request.GET.get('search', '').strip()
        account_type = self.request.GET.get('account_type', '').strip()
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(account_number__icontains=search) |
                (Q(holder_user__first_name__icontains=search) | Q(holder_user__last_name__icontains=search) | Q(holder_user__username__icontains=search))
            )
        if account_type and account_type in ('company_bank', 'petty_cash'):
            qs = qs.filter(account_type=account_type)
        return qs.order_by('account_type', 'title')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.method != 'POST':
            context['form'] = FinancialAccountForm(user=self.request.user)
        # context['all_users'] = User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username')
        context['all_users'] = User.objects.order_by('first_name', 'last_name', 'username')
        base_query = self.request.GET.copy()
        base_query.pop('page', None)
        context['pagination_base_query'] = base_query.urlencode()

        # Compute per-account balances from FinancialEntry transactions:
        # - income: add to `account`
        # - expense: subtract from `account`
        # - transfer: subtract from `account`, add to `to_account`
        user_org = get_user_org(self.request.user)
        accounts_page = context.get('accounts')  # Page object
        if accounts_page is not None:
            account_ids = [a.id for a in accounts_page]
            balances_by_account_id = {aid: 0 for aid in account_ids}
            incoming_by_account_id = {aid: 0 for aid in account_ids}
            outgoing_by_account_id = {aid: 0 for aid in account_ids}

            if user_org and account_ids:
                # Aggregate outgoing (expense + transfer-from)
                expense_qs = FinancialEntry.objects.filter(
                    created_by__org=user_org,
                    entry_type='expense',
                    account_id__in=account_ids,
                ).values('account_id').annotate(total=Sum('amount'))

                transfer_out_qs = FinancialEntry.objects.filter(
                    created_by__org=user_org,
                    entry_type='transfer',
                    account_id__in=account_ids,
                ).values('account_id').annotate(total=Sum('amount'))

                # Aggregate incoming (income + transfer-to)
                income_qs = FinancialEntry.objects.filter(
                    created_by__org=user_org,
                    entry_type='income',
                    account_id__in=account_ids,
                ).values('account_id').annotate(total=Sum('amount'))

                transfer_in_qs = FinancialEntry.objects.filter(
                    created_by__org=user_org,
                    entry_type='transfer',
                    to_account_id__in=account_ids,
                ).values('to_account_id').annotate(total=Sum('amount'))

                for row in income_qs:
                    balances_by_account_id[row['account_id']] += row['total'] or 0
                    incoming_by_account_id[row['account_id']] += row['total'] or 0
                for row in expense_qs:
                    balances_by_account_id[row['account_id']] -= row['total'] or 0
                    outgoing_by_account_id[row['account_id']] += row['total'] or 0
                for row in transfer_out_qs:
                    balances_by_account_id[row['account_id']] -= row['total'] or 0
                    outgoing_by_account_id[row['account_id']] += row['total'] or 0
                for row in transfer_in_qs:
                    balances_by_account_id[row['to_account_id']] += row['total'] or 0
                    incoming_by_account_id[row['to_account_id']] += row['total'] or 0

            # Attach computed balance to each account instance for template rendering
            for acc in accounts_page:
                acc.current_balance = balances_by_account_id.get(acc.id, 0)
                acc.incoming_total = incoming_by_account_id.get(acc.id, 0)
                acc.outgoing_total = outgoing_by_account_id.get(acc.id, 0)

        return context


class FinancialAccountCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'finance/financial_accounts/list.html'
    model = FinancialAccount
    form_class = FinancialAccountForm
    success_message = 'حساب جدید با موفقیت ایجاد شد'
    success_url = reverse_lazy('finance:financial-accounts')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        if not get_user_org(user) and not user.is_superuser:
            form.add_error(None, 'سازمان کاربر مشخص نیست.')
            return self.form_invalid(form)
        assign_org_from_user(form.instance, user)
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['accounts'] = get_accounts_queryset(self.request.user)
        context['all_users'] = User.objects.order_by('first_name', 'last_name', 'username')
        return context


class FinancialAccountUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'finance/financial_accounts/list.html'
    model = FinancialAccount
    form_class = FinancialAccountForm
    success_message = 'حساب با موفقیت به‌روزرسانی شد'
    success_url = reverse_lazy('finance:financial-accounts')
    context_object_name = 'account'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        return get_accounts_queryset(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        context['accounts'] = get_accounts_queryset(self.request.user)
        context['all_users'] = User.objects.order_by('first_name', 'last_name', 'username')
        return context


class FinancialAccountDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, View):
    success_message = 'حساب حذف شد'

    def post(self, request, *args, **kwargs):
        try:
            user = request.user
            qs = get_accounts_queryset(user)
            account = qs.get(pk=kwargs['pk'])
            account.delete()
            messages.success(request, self.success_message)
        except FinancialAccount.DoesNotExist:
            messages.error(request, 'حساب مورد نظر یافت نشد')
        except Exception as e:
            messages.error(request, f'خطا در حذف حساب: {str(e)}')
        return redirect('finance:financial-accounts')

    def get(self, request, *args, **kwargs):
        return redirect('finance:financial-accounts')


# ==================== Financial Dashboard ====================
class FinancialDashboardView(LoginRequiredMixin, SensitiveDataAccessMixin, generic.TemplateView):
    template_name = 'finance/dashboard/dashboard.html'
    
    def get(self, request, *args, **kwargs):
        # Check if it's an AJAX request
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        response = super().get(request, *args, **kwargs)
        
        # If AJAX request, return JSON with HTML content
        if is_ajax:
            from django.template.loader import render_to_string
            context = self.get_context_data(**kwargs)
            # Render dashboard content with full context
            dashboard_html = render_to_string('finance/dashboard/dashboard_content.html', context, request=request)
            return JsonResponse({'html': dashboard_html})
        
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = user.org
        
        # Initialize default values
        context['all_projects'] = Project.objects.none()
        context['selected_project_id'] = None
        context['period'] = 'month'
        context['date_from'] = None
        context['date_to'] = None
        context['project_data'] = []
        context['total_income'] = 0
        context['total_expense'] = 0
        context['total_salary_cost'] = 0
        context['total_net'] = 0
        context['total_income_formatted'] = "0"
        context['total_expense_formatted'] = "0"
        context['total_salary_cost_formatted'] = "0"
        context['total_net_formatted'] = "0"
        
        if not user_org:
            return context
        
        try:
            # Get date filters
            date_from = self.request.GET.get('date_from', None)
            date_to = self.request.GET.get('date_to', None)
            project_id = self.request.GET.get('project', None)
            period = self.request.GET.get('period', 'month')  # all, month, custom
            
            today = datetime.now().date()
            
            # Set date range based on period
            # We need both Jalali (for FinancialEntry.date) and Gregorian (for WorkTask.deadline)
            date_from_jalali = None
            date_to_jalali = None
            date_from_greg = None
            date_to_greg = None
            
            if period == 'month':
                # For month period, we need to use Jalali calendar
                # Get first and last day of current Jalali month
                import jdatetime
                today_jalali = jdatetime.date.fromgregorian(date=today)
                first_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
                
                # Calculate last day of current Jalali month
                if today_jalali.month == 12:
                    last_of_month_jalali = jdatetime.date(today_jalali.year + 1, 1, 1) - timedelta(days=1)
                else:
                    last_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1) - timedelta(days=1)
                
                # Set Jalali dates for filtering entries
                date_from_jalali = first_of_month_jalali
                date_to_jalali = last_of_month_jalali
                
                # Convert to Gregorian for filtering tasks
                date_from_greg = first_of_month_jalali.togregorian()
                date_to_greg = last_of_month_jalali.togregorian()
                
            elif period == 'all':
                date_from_jalali = None
                date_to_jalali = None
                date_from_greg = None
                date_to_greg = None
            else:
                # For custom period, dates come as Jalali strings from request
                # Convert jalali dates if provided
                if date_from and isinstance(date_from, str):
                    try:
                        date_parts = date_from.split('/')
                        if len(date_parts) == 3:
                            year = int(date_parts[0])
                            month = int(date_parts[1])
                            day = int(date_parts[2])
                            date_from_jalali = basejdatetime.date(year, month, day)
                            date_from_greg = date_from_jalali.togregorian()
                        else:
                            date_from_jalali = None
                            date_from_greg = None
                    except (ValueError, IndexError):
                        date_from_jalali = None
                        date_from_greg = None
                
                if date_to and isinstance(date_to, str):
                    try:
                        date_parts = date_to.split('/')
                        if len(date_parts) == 3:
                            year = int(date_parts[0])
                            month = int(date_parts[1])
                            day = int(date_parts[2])
                            date_to_jalali = basejdatetime.date(year, month, day)
                            date_to_greg = date_to_jalali.togregorian()
                        else:
                            date_to_jalali = None
                            date_to_greg = None
                    except (ValueError, IndexError):
                        date_to_jalali = None
                        date_to_greg = None
            
            # Check if user is project manager (has created any projects)
            is_project_manager = Project.objects.filter(created_by=user).exists()
            
            # Get projects (full list for filter select)
            if user.is_superuser or user.is_main_manager:
                all_projects = Project.objects.filter(created_by__org=user_org)
            elif is_project_manager:
                # Project manager: their projects + invited projects
                all_projects = Project.objects.filter(
                    Q(created_by=user, created_by__org=user_org) | Q(invited_users=user, created_by__org=user_org)
                ).distinct()
            else:
                all_projects = Project.objects.none()
            
            projects = all_projects
            if project_id:
                try:
                    projects = projects.filter(id=int(project_id))
                except ValueError:
                    pass
            
            context['all_projects'] = all_projects
            context['selected_project_id'] = project_id
            context['period'] = period
            # Store original date_from and date_to for template (as strings if custom, None if all/month)
            context['date_from'] = self.request.GET.get('date_from', None) if period == 'custom' else None
            context['date_to'] = self.request.GET.get('date_to', None) if period == 'custom' else None

            # When no project is selected and a specific time range is applied,
            # show only projects that had activity (income/expense/work hours).
            has_specific_period = (
                period == 'month' or
                (period == 'custom' and (date_from_jalali is not None or date_to_jalali is not None))
            )
            should_filter_inactive_projects = (not project_id) and has_specific_period
            
            # Optimize: Get all entries and tasks in bulk queries
            project_ids = list(projects.values_list('id', flat=True))
            
            if not project_ids:
                return context
            
            # Get financial entries based on user role
            if user.is_superuser or user.is_main_manager:
                # Superuser/Main Manager: all entries from all projects
                entries_qs = FinancialEntry.objects.filter(
                    project_id__in=project_ids,
                    pm_status='approved'
                )
            elif is_project_manager:
                # Project manager:
                # - All entries from projects they created
                # - Only their own entries from invited projects
                owned_project_ids = [p.id for p in projects if p.created_by == user]
                invited_project_ids = [p.id for p in projects if p.created_by != user]
                
                entries_qs = FinancialEntry.objects.filter(
                    Q(project_id__in=owned_project_ids) | Q(project_id__in=invited_project_ids, created_by=user),
                    pm_status='approved'
                )
            else:
                # Regular user: only entries they created
                entries_qs = FinancialEntry.objects.none()
            
            # Filter entries by date - use Jalali dates for jDateField
            if date_from_jalali:
                entries_qs = entries_qs.filter(date__gte=date_from_jalali)
            
            if date_to_jalali:
                entries_qs = entries_qs.filter(date__lte=date_to_jalali)

            # Projects that have at least one financial entry in the selected range
            active_entry_project_ids = set(
                entries_qs.values_list('project_id', flat=True).distinct()
            )
            
            # Get all tasks for all projects at once (approved + done only for salary consistency)
            tasks_qs = WorkTask.objects.filter(
                project_id__in=project_ids,
                assigned_to__isnull=False,
                status='done'
            ).exclude(
                status='deleted'
            ).exclude(
                Q(pm_status='rejected') | Q(admin_status='rejected')
            )
            
            # Filter tasks by date - use Gregorian dates for done_at
            if date_from_greg:
                tasks_qs = tasks_qs.filter(done_at__date__gte=date_from_greg)
            if date_to_greg:
                tasks_qs = tasks_qs.filter(done_at__date__lte=date_to_greg)
            
            # Group entries by project_id and calculate sums directly (more efficient)
            entries_by_project = {}
            
            for entry in entries_qs.values('project_id', 'entry_type', 'amount', 'id', 'title'):
                project_id = entry['project_id']
                entry_type = entry.get('entry_type')
                amount = entry.get('amount', 0)
                entry_id = entry.get('id')
                entry_title = entry.get('title', '')
                
                if not project_id or not amount:
                    continue
                
                if project_id not in entries_by_project:
                    entries_by_project[project_id] = {'income': 0, 'expense': 0}
                
                if entry_type == 'income':
                    entries_by_project[project_id]['income'] += amount
                elif entry_type == 'expense':
                    entries_by_project[project_id]['expense'] += amount
            
            # Group tasks by project_id and calculate salary costs using salary history (optimized)
            tasks_by_project = {}
            work_hours_by_project = {}
            approved_work_hours_by_project = {}
            approved_work_cost_by_project = {}
            # Get all tasks with related user and deadline
            tasks_data = list(tasks_qs.values_list('project_id', 'priority', 'deadline', 'assigned_to_id'))
            approved_tasks_data = list(tasks_data)
            
            if tasks_data:
                # Get all users from tasks to fetch them in one query (optimized)
                # Don't use .only() to avoid recursion issues with User model __init__
                user_ids = set([task[3] for task in tasks_data if task[3]])  # assigned_to_id is at index 3
                if user_ids:
                    users_dict = {u.id: u for u in User.objects.filter(id__in=user_ids)}
                else:
                    users_dict = {}
                
                # Prepare user-date pairs for bulk salary lookup (use user_id instead of user object to avoid recursion)
                user_date_pairs = []
                task_index_map = []
                
                for idx, task_data in enumerate(tasks_data):
                    project_id = task_data[0]
                    priority = task_data[1]
                    deadline = task_data[2]
                    assigned_to_id = task_data[3]

                    if project_id and priority:
                        work_hours_by_project[project_id] = work_hours_by_project.get(project_id, 0) + priority
                    
                    if not assigned_to_id or not priority or not deadline:
                        continue
                    
                    if assigned_to_id not in users_dict:
                        continue
                    
                    user_date_pairs.append((assigned_to_id, deadline))
                    task_index_map.append((idx, project_id, priority, assigned_to_id))
                
                # Bulk get salaries for all user-date pairs
                salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(user_date_pairs, users_dict)
                
                # Calculate costs
                for (idx, project_id, priority, user_id), (user_id_pair, deadline) in zip(task_index_map, user_date_pairs):
                    user_salary = salaries_dict.get((user_id_pair, deadline))
                    
                    if user_salary:
                        if project_id not in tasks_by_project:
                            tasks_by_project[project_id] = 0
                        tasks_by_project[project_id] += priority * user_salary

            if approved_tasks_data:
                approved_user_ids = set([task[3] for task in approved_tasks_data if task[3]])
                if approved_user_ids:
                    approved_users_dict = {u.id: u for u in User.objects.filter(id__in=approved_user_ids)}
                else:
                    approved_users_dict = {}

                approved_user_date_pairs = []
                approved_task_index_map = []

                for idx, task_data in enumerate(approved_tasks_data):
                    project_id = task_data[0]
                    priority = task_data[1]
                    deadline = task_data[2]
                    assigned_to_id = task_data[3]

                    if project_id and priority:
                        approved_work_hours_by_project[project_id] = approved_work_hours_by_project.get(project_id, 0) + priority

                    if not assigned_to_id or not priority or not deadline:
                        continue

                    if assigned_to_id not in approved_users_dict:
                        continue

                    approved_user_date_pairs.append((assigned_to_id, deadline))
                    approved_task_index_map.append((idx, project_id, priority, assigned_to_id))

                approved_salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(
                    approved_user_date_pairs, approved_users_dict
                )

                for (idx, project_id, priority, user_id), (user_id_pair, deadline) in zip(approved_task_index_map, approved_user_date_pairs):
                    user_salary = approved_salaries_dict.get((user_id_pair, deadline))

                    if user_salary:
                        if project_id not in approved_work_cost_by_project:
                            approved_work_cost_by_project[project_id] = 0
                        approved_work_cost_by_project[project_id] += priority * user_salary

            # Group pre-invoices by project for forecasted income in selected period
            pre_invoices_qs = PreInvoice.objects.filter(project_id__in=project_ids)
            if date_from_jalali:
                pre_invoices_qs = pre_invoices_qs.filter(invoice_date__gte=date_from_jalali)
            if date_to_jalali:
                pre_invoices_qs = pre_invoices_qs.filter(invoice_date__lte=date_to_jalali)

            forecast_income_by_project = {
                row['project_id']: (row['total_forecast_income'] or 0)
                for row in pre_invoices_qs.values('project_id').annotate(total_forecast_income=Sum('receivable_amount'))
            }
            paid_income_by_project = {
                row['project_id']: (row['total_paid_income'] or 0)
                for row in pre_invoices_qs.filter(payment_status='paid', finance_status='approved').values('project_id').annotate(
                    total_paid_income=Sum('receivable_amount')
                )
            }
            
            # Determine project type by all-time paid pre-invoices (aligned with dashboard income logic).
            income_all_time_qs = PreInvoice.objects.filter(
                project_id__in=project_ids,
                payment_status='paid',
                finance_status='approved',
            )
            all_time_income = {
                row['project_id']: (row['total_income'] or 0)
                for row in income_all_time_qs.values('project_id').annotate(total_income=Sum('receivable_amount'))
            }
            # Calculate financial data for each project
            project_data = []
            total_income = 0
            total_expense = 0
            total_salary_cost = 0
            total_net = 0

            projects_for_dashboard = list(projects)
            if should_filter_inactive_projects:
                active_project_ids = set()
                active_project_ids.update(active_entry_project_ids)

                for pid, total_hours in work_hours_by_project.items():
                    if total_hours and total_hours > 0:
                        active_project_ids.add(pid)

                projects_for_dashboard = [p for p in projects_for_dashboard if p.id in active_project_ids]

            for project in projects_for_dashboard:
                project_id = project.id
                
                # Income: paid pre-invoices in selected period
                income = paid_income_by_project.get(project_id, 0)
                expense = entries_by_project.get(project_id, {}).get('expense', 0)
                
                # Get salary cost from grouped tasks (for selected period)
                salary_cost = tasks_by_project.get(project_id, 0)
                forecast_income = forecast_income_by_project.get(project_id, 0)
                unrealized_income = forecast_income - income
                
                # Calculate total cost (expense + salary_cost)
                total_cost = expense + salary_cost
                
                # Calculate net (income - total_cost)
                net = income - total_cost
                
                # Check if project is negative (for warning)
                is_negative = net < 0
                
                # Determine project type: income-generating if has income from beginning, otherwise capital
                # Use pre-calculated all-time income from ProjectFinancialStatus
                total_income_all_time = all_time_income.get(project_id, 0)
                
                project_type = 'درآمدزا' if total_income_all_time > 0 else 'سرمایه‌ای'
                
                project_data.append({
                    'project': project,
                    'income': income,
                    'forecast_income': forecast_income,
                    'unrealized_income': unrealized_income,
                    'expense': expense,
                    'salary_cost': salary_cost,
                    'total_cost': total_cost,
                    'net': net,
                    'net_absolute': abs(net),
                    'is_negative': is_negative,
                    'project_type': project_type,
                    'approved_work_hours': approved_work_hours_by_project.get(project_id, 0),
                    'approved_work_cost': approved_work_cost_by_project.get(project_id, 0),
                })
                
                total_income += income
                total_expense += expense
                total_salary_cost += salary_cost
                total_net += net
            
            # Calculate total cost (expense + salary_cost)
            total_cost = total_expense + total_salary_cost
            
            # Sort: first income-generating projects, then capital projects
            context['project_data'] = sorted(project_data, key=lambda x: (0 if x['project_type'] == 'درآمدزا' else 1, -x['net']))
            context['total_income'] = total_income
            context['total_expense'] = total_expense
            context['total_salary_cost'] = total_salary_cost
            context['total_cost'] = total_cost
            context['total_net'] = total_net
            
            # Format numbers with thousand separators (remove decimal zeros)
            context['total_income_formatted'] = f"{int(total_income):,}" if total_income % 1 == 0 else f"{total_income:,}"
            context['total_expense_formatted'] = f"{int(total_expense):,}" if total_expense % 1 == 0 else f"{total_expense:,}"
            context['total_salary_cost_formatted'] = f"{int(total_salary_cost):,}" if total_salary_cost % 1 == 0 else f"{total_salary_cost:,}"
            context['total_cost_formatted'] = f"{int(total_cost):,}" if total_cost % 1 == 0 else f"{total_cost:,}"
            context['total_net_formatted'] = f"{int(total_net):,}" if total_net % 1 == 0 else f"{total_net:,}"
            
        except Exception as e:
            # Log error in production, but don't break the page
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error in FinancialDashboardView: {str(e)}", exc_info=True)
            messages.error(self.request, f"خطا در بارگذاری داشبورد: {str(e)}")
        
        return context


class FinancialDashboardExportExcelView(LoginRequiredMixin, SensitiveDataAccessMixin, View):
    def get(self, request):
        dashboard_view = FinancialDashboardView()
        dashboard_view.request = request
        dashboard_view.args = ()
        dashboard_view.kwargs = {}
        context = dashboard_view.get_context_data()

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})

        row_idx = 0
        worksheet.write(row_idx, 0, 'گزارش داشبورد مالی', header_format)
        row_idx += 1

        period_map = {
            'all': 'از ابتدای پروژه',
            'month': 'از ابتدای ماه',
            'custom': 'سفارشی',
        }
        period = context.get('period', 'all')
        worksheet.write(row_idx, 0, 'بازه زمانی')
        worksheet.write(row_idx, 1, period_map.get(period, period))
        row_idx += 1

        selected_project_id = context.get('selected_project_id')
        selected_project_title = 'همه پروژه‌ها'
        if selected_project_id:
            selected_project = Project.objects.filter(pk=selected_project_id).first()
            if selected_project:
                selected_project_title = selected_project.title
        worksheet.write(row_idx, 0, 'پروژه')
        worksheet.write(row_idx, 1, selected_project_title)
        row_idx += 1

        worksheet.write(row_idx, 0, 'از تاریخ')
        worksheet.write(row_idx, 1, context.get('date_from') or '-')
        row_idx += 1

        worksheet.write(row_idx, 0, 'تا تاریخ')
        worksheet.write(row_idx, 1, context.get('date_to') or '-')
        row_idx += 2

        summary_headers = ['کل درآمد', 'کل هزینه مالی', 'کل هزینه حقوق', 'کل هزینه', 'سود/زیان خالص']
        summary_values = [
            context.get('total_income', 0),
            context.get('total_expense', 0),
            context.get('total_salary_cost', 0),
            context.get('total_cost', 0),
            context.get('total_net', 0),
        ]
        for col, title in enumerate(summary_headers):
            worksheet.write(row_idx, col, title, header_format)
        row_idx += 1
        for col, value in enumerate(summary_values):
            worksheet.write(row_idx, col, value)
        row_idx += 2

        headers = [
            'پروژه', 'نوع پروژه', 'درآمد (ریال)', 'درآمد پیش‌بینی‌شده (ریال)', 'درآمد محقق‌نشده (ریال)',
            'هزینه مالی (ریال)', 'هزینه حقوق (ریال)', 'هزینه کل (ریال)', 'سود/زیان (ریال)', 'وضعیت'
        ]
        for col, title in enumerate(headers):
            worksheet.write(row_idx, col, title, header_format)
        row_idx += 1

        for item in context.get('project_data', []):
            row = [
                item['project'].title if item.get('project') else '',
                item.get('project_type', ''),
                item.get('income', 0),
                item.get('forecast_income', 0),
                item.get('unrealized_income', 0),
                item.get('expense', 0),
                item.get('salary_cost', 0),
                item.get('total_cost', 0),
                item.get('net', 0),
                'هشدار' if item.get('is_negative') else 'سالم',
            ]
            for col, value in enumerate(row):
                worksheet.write(row_idx, col, value)
            row_idx += 1

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="financial_dashboard_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class PaymentDelayReportView(LoginRequiredMixin, SensitiveDataAccessMixin, View):
    """
    Pre-invoice forecast (all registered) vs paid (payment_status=paid) per project,
    plus Jalali month delay for paid lines (invoice_date vs payment_completed_at).
    """

    def get(self, request, *args, **kwargs):
        user = request.user
        user_org = user.org
        if not user_org:
            html = render_to_string(
                'finance/dashboard/payment_delay_modal_body.html',
                {'error': 'سازمان یافت نشد', 'rows': []},
                request=request,
            )
            return JsonResponse({'html': html})

        is_project_manager = Project.objects.filter(created_by=user).exists()
        if user.is_superuser or user.is_main_manager:
            projects = Project.objects.filter(created_by__org=user_org)
        elif is_project_manager:
            projects = Project.objects.filter(
                Q(created_by=user, created_by__org=user_org) | Q(invited_users=user, created_by__org=user_org)
            ).distinct()
        else:
            projects = Project.objects.none()

        rows = []
        for project in projects.order_by('title'):
            invs = PreInvoice.objects.filter(project=project)
            total_forecast = invs.aggregate(s=Sum('receivable_amount'))['s'] or 0
            paid_qs = invs.filter(payment_status='paid', finance_status='approved')
            total_paid = paid_qs.aggregate(s=Sum('receivable_amount'))['s'] or 0
            gap = total_forecast - total_paid
            delays = []
            paid_lines = []
            for inv in paid_qs:
                dm = inv.get_payment_delay_jalali_months()
                if dm is not None:
                    delays.append(dm)
                pca = inv.payment_completed_at
                if pca is not None and hasattr(pca, 'strftime'):
                    pca_s = pca.strftime('%Y/%m/%d')
                else:
                    pca_s = ''
                idate = inv.invoice_date
                idate_s = idate.strftime('%Y/%m/%d') if idate and hasattr(idate, 'strftime') else ''
                paid_lines.append({
                    'proforma_invoice_number': inv.proforma_invoice_number,
                    'receivable_amount': inv.receivable_amount,
                    'invoice_date': idate_s,
                    'payment_completed_at': pca_s or None,
                    'delay_months': dm if dm is not None else 0,
                })
            max_d = max(delays) if delays else 0
            avg_d = (sum(delays) / len(delays)) if delays else 0
            if gap > 0 or max_d > 0:
                rows.append({
                    'project': project,
                    'total_forecast': total_forecast,
                    'total_paid': total_paid,
                    'gap': gap,
                    'max_delay_months': max_d,
                    'avg_delay_months': round(avg_d, 1),
                    'paid_lines': paid_lines,
                })

        html = render_to_string(
            'finance/dashboard/payment_delay_modal_body.html',
            {'rows': rows, 'error': None},
            request=request,
        )
        return JsonResponse({'html': html})


def get_salary_cost_details(request):
    """Get detailed salary cost breakdown by user"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
    
    user = request.user
    user_org = user.org

    if not user.has_access_to_sensitive_data:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
    
    if not user_org:
        return JsonResponse({'error': 'سازمان یافت نشد'}, status=400)
    
    try:
        # Get filters from request
        date_from = request.GET.get('date_from', None)
        date_to = request.GET.get('date_to', None)
        project_id = request.GET.get('project', None)
        period = request.GET.get('period', 'month')
        
        today = datetime.now().date()
        
        # Set date range based on period
        if period == 'month':
            # For month period, use Jalali calendar
            import jdatetime
            today_jalali = jdatetime.date.fromgregorian(date=today)
            first_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
            
            # Calculate last day of current Jalali month
            if today_jalali.month == 12:
                last_of_month_jalali = jdatetime.date(today_jalali.year + 1, 1, 1) - timedelta(days=1)
            else:
                last_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1) - timedelta(days=1)
            
            # Convert to Gregorian for date_from and date_to (used for tasks)
            date_from = first_of_month_jalali.togregorian()
            date_to = last_of_month_jalali.togregorian()
        elif period == 'all':
            date_from = None
            date_to = None
        
        # Convert jalali dates if provided (for custom period)
        if date_from and isinstance(date_from, str):
            try:
                date_parts = date_from.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_from = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_from = None
            except (ValueError, IndexError):
                date_from = None
        
        if date_to and isinstance(date_to, str):
            try:
                date_parts = date_to.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_to = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_to = None
            except (ValueError, IndexError):
                date_to = None
        
        # Check if user is project manager (has created any projects)
        is_project_manager = Project.objects.filter(created_by=user).exists()
        
        # Get projects
        if user.is_superuser:
            projects = Project.objects.all()
        elif user.is_main_manager:
            projects = Project.objects.filter(created_by__org=user_org)
        elif is_project_manager:
            # Project manager: their projects + invited projects
            projects = Project.objects.filter(
                Q(created_by=user, created_by__org=user_org) | Q(invited_users=user, created_by__org=user_org)
            ).distinct()
        else:
            # Regular user: only invited projects
            projects = Project.objects.filter(
                Q(created_by__org=user_org) & Q(invited_users=user)
            ).distinct()
        
        if project_id:
            try:
                projects = projects.filter(id=int(project_id))
            except ValueError:
                pass
        
        project_ids = list(projects.values_list('id', flat=True))
        
        if not project_ids:
            return JsonResponse({
                'users': [],
                'total_hours': 0,
                'total_cost': 0,
                'unapproved_total_hours': 0,
                'unapproved_total_cost': 0,
                'unapproved_tasks_count': 0,
            })
        
        # Base tasks in filtered scope (date/project/access)
        base_tasks_qs = WorkTask.objects.filter(
            project_id__in=project_ids,
            assigned_to__isnull=False
        ).exclude(
            status='deleted'
        )
        
        if date_from:
            base_tasks_qs = base_tasks_qs.filter(deadline__gte=date_from)
        if date_to:
            base_tasks_qs = base_tasks_qs.filter(deadline__lte=date_to)

        considered_tasks_qs = base_tasks_qs.filter(status='done').exclude(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        )

        def calculate_task_costs_by_user(tasks_queryset):
            users_data = {}
            tasks_data = list(tasks_queryset.values_list(
                'assigned_to_id', 'priority', 'done_at', 'deadline',
                'assigned_to__first_name', 'assigned_to__last_name',
                'assigned_to__username'
            ))

            if tasks_data:
                user_ids = set([task[0] for task in tasks_data if task[0]])
                if user_ids:
                    users_dict = {u.id: u for u in User.objects.filter(id__in=user_ids)}
                else:
                    users_dict = {}

                user_date_pairs = []
                task_index_map = []

                for idx, task_data_item in enumerate(tasks_data):
                    assigned_to_id = task_data_item[0]
                    priority = task_data_item[1]
                    done_at = task_data_item[2]
                    deadline = task_data_item[3]
                    first_name = task_data_item[4]
                    last_name = task_data_item[5]
                    username = task_data_item[6]

                    salary_date = None
                    if done_at:
                        if isinstance(done_at, datetime):
                            salary_date = done_at.date()
                        elif isinstance(done_at, date):
                            salary_date = done_at
                    if not salary_date:
                        salary_date = deadline

                    if not assigned_to_id or not priority or not salary_date:
                        continue
                    if assigned_to_id not in users_dict:
                        continue

                    user_date_pairs.append((assigned_to_id, salary_date))
                    task_index_map.append((idx, assigned_to_id, priority, first_name, last_name, username))

                salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(user_date_pairs, users_dict)

                for (idx, user_id, priority, first_name, last_name, username), (user_id_pair, deadline) in zip(task_index_map, user_date_pairs):
                    user_salary = salaries_dict.get((user_id_pair, deadline))
                    if not user_salary:
                        continue

                    if user_id not in users_data:
                        full_name = f"{first_name} {last_name}".strip() if first_name or last_name else username
                        users_data[user_id] = {
                            'user_id': user_id,
                            'full_name': full_name or username,
                            'username': username,
                            'priority_cost': user_salary,
                            'total_hours': 0,
                            'total_cost': 0,
                            'tasks_count': 0
                        }

                    users_data[user_id]['total_hours'] += priority
                    users_data[user_id]['total_cost'] += priority * user_salary
                    users_data[user_id]['tasks_count'] += 1

            users_list = list(users_data.values())
            users_list.sort(key=lambda x: x['total_cost'], reverse=True)
            total_hours = sum(user['total_hours'] for user in users_list)
            total_cost = sum(user['total_cost'] for user in users_list)
            total_tasks = sum(user['tasks_count'] for user in users_list)
            return users_list, total_hours, total_cost, total_tasks

        users_list, total_hours, total_cost, considered_tasks_count = calculate_task_costs_by_user(considered_tasks_qs)
        
        return JsonResponse({
            'users': users_list,
            'total_hours': total_hours,
            'total_cost': total_cost,
            'unapproved_total_hours': 0,
            'unapproved_total_cost': 0,
            'unapproved_tasks_count': 0,
            'considered_tasks_count': considered_tasks_count,
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in get_salary_cost_details: {str(e)}", exc_info=True)
        return JsonResponse({'error': f'خطا در بارگذاری داده‌ها: {str(e)}'}, status=500)


def get_project_details(request):
    """Get detailed financial entries and tasks for a specific project"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
    
    user = request.user
    user_org = user.org
    
    if not user.has_access_to_sensitive_data:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)

    if not user_org and not user.is_superuser:
        return JsonResponse({'error': 'سازمان یافت نشد'}, status=400)
    
    try:
        # Get project_id from request
        project_id = request.GET.get('project_id', None)
        if not project_id:
            return JsonResponse({'error': 'شناسه پروژه ارسال نشد'}, status=400)
        
        try:
            project_id = int(project_id)
        except ValueError:
            return JsonResponse({'error': 'شناسه پروژه نامعتبر است'}, status=400)
        
        # Check if user is project manager (has created any projects)
        is_project_manager = Project.objects.filter(created_by=user).exists()
        
        # Check if user has access to this project
        if user.is_superuser:
            project = Project.objects.filter(id=project_id).first()
        elif user.is_main_manager:
            project = Project.objects.filter(id=project_id, created_by__org=user_org).first()
        elif is_project_manager:
            # Project manager: their projects + invited projects
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) & 
                (Q(created_by=user) | Q(invited_users=user))
            ).distinct().first()
        else:
            # Regular user: only invited projects
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) & Q(invited_users=user)
            ).distinct().first()
        
        if not project:
            return JsonResponse({'error': 'پروژه یافت نشد یا دسترسی ندارید'}, status=404)
        
        # Get filters from request
        date_from = request.GET.get('date_from', None)
        date_to = request.GET.get('date_to', None)
        period = request.GET.get('period', 'month')
        
        today = datetime.now().date()
        
        # Set date range based on period
        if period == 'month':
            # For month period, use Jalali calendar
            import jdatetime
            today_jalali = jdatetime.date.fromgregorian(date=today)
            first_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
            
            # Calculate last day of current Jalali month
            if today_jalali.month == 12:
                last_of_month_jalali = jdatetime.date(today_jalali.year + 1, 1, 1) - timedelta(days=1)
            else:
                last_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1) - timedelta(days=1)
            
            # Convert to Gregorian for date_from and date_to (used for tasks)
            date_from = first_of_month_jalali.togregorian()
            date_to = last_of_month_jalali.togregorian()
        elif period == 'all':
            date_from = None
            date_to = None
        
        # Convert jalali dates if provided (for custom period)
        if date_from and isinstance(date_from, str):
            try:
                date_parts = date_from.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_from = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_from = None
            except (ValueError, IndexError):
                date_from = None
        
        if date_to and isinstance(date_to, str):
            try:
                date_parts = date_to.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_to = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_to = None
            except (ValueError, IndexError):
                date_to = None
        
        # Check if user is project manager (has created any projects)
        is_project_manager = Project.objects.filter(created_by=user).exists()
        
        # Get financial entries based on user role
        if user.is_superuser or user.is_main_manager:
            # Superuser/Main Manager: all entries from this project
            entries_qs = FinancialEntry.objects.filter(
                project_id=project_id,
                pm_status='approved'
            ).select_related('created_by', 'project_manager')
        elif is_project_manager:
            # Project manager:
            # - If project is created by user: see all entries
            # - If project is invited: see only entries they created
            if project.created_by == user:
                entries_qs = FinancialEntry.objects.filter(
                    project_id=project_id,
                    pm_status='approved'
                ).select_related('created_by', 'project_manager')
            else:
                # Invited project: only entries they created
                entries_qs = FinancialEntry.objects.filter(
                    project_id=project_id,
                    created_by=user,
                    pm_status='approved'
                ).select_related('created_by', 'project_manager')
        else:
            # Regular user: only entries they created
            entries_qs = FinancialEntry.objects.filter(
                project_id=project_id,
                created_by=user,
                pm_status='approved'
            ).select_related('created_by', 'project_manager')
        
        # Filter by date - convert Gregorian to Jalali for jDateField comparison
        if date_from:
            try:
                import jdatetime
                date_from_jalali = jdatetime.date.fromgregorian(date=date_from)
                entries_qs = entries_qs.filter(date__gte=date_from_jalali)
            except Exception:
                pass
        
        if date_to:
            try:
                import jdatetime
                date_to_jalali = jdatetime.date.fromgregorian(date=date_to)
                entries_qs = entries_qs.filter(date__lte=date_to_jalali)
            except Exception:
                pass
        
        # Get tasks based on user role
        if user.is_superuser:
            # Superuser: all tasks from this project
            tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            ).exclude(
                status='deleted'
            ).select_related('assigned_to')
        elif user.is_main_manager:
            # Main manager: all tasks from this project (already checked org via project)
            tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            ).exclude(
                status='deleted'
            ).select_related('assigned_to')
        elif is_project_manager:
            # Project manager:
            # - If project is created by user: see all tasks
            # - If project is invited: see only tasks assigned to them or created by them
            if project.created_by == user:
                tasks_qs = WorkTask.objects.filter(
                    project_id=project_id,
                    assigned_to__isnull=False,
                    status='done'
                ).exclude(
                    status='deleted'
                ).select_related('assigned_to')
            else:
                # Invited project: only tasks assigned to them or created by them
                tasks_qs = WorkTask.objects.filter(
                    project_id=project_id,
                    assigned_to__isnull=False,
                    status='done'
                ).filter(
                    Q(assigned_to=user) | Q(created_by=user)
                ).exclude(
                    status='deleted'
                ).select_related('assigned_to')
        else:
            # Regular user: only tasks assigned to them or created by them
            tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            ).filter(
                Q(assigned_to=user) | Q(created_by=user)
            ).exclude(
                status='deleted'
            ).select_related('assigned_to')

        tasks_qs = tasks_qs.exclude(Q(pm_status='rejected') | Q(admin_status='rejected'))
        
        if date_from:
            tasks_qs = tasks_qs.filter(deadline__gte=date_from)
        if date_to:
            tasks_qs = tasks_qs.filter(deadline__lte=date_to)
        
        # Prepare entries data
        entries_data = []
        for entry in entries_qs:
            entries_data.append({
                'id': entry.id,
                'title': entry.title,
                'entry_type': entry.entry_type,
                'entry_type_display': entry.get_entry_type_display(),
                'amount': entry.amount,
                'date': entry.get_date_shamsi() if hasattr(entry, 'get_date_shamsi') else str(entry.date),
                'description': entry.description or '',
                'created_by': entry.created_by.get_full_name() or entry.created_by.username,
                'pm_status': entry.pm_status,
                'admin_status': entry.admin_status,
            })
        
        # Prepare tasks data using salary history
        tasks_data = []
        for task in tasks_qs:
            assigned_to = task.assigned_to
            priority = task.priority or 0
            
            # Get user salary at task deadline date
            user_salary = 0
            if assigned_to and task.deadline:
                user_salary = UserSalaryHistory.get_user_salary_at_date(
                    assigned_to,
                    task.deadline
                ) or 0
            
            task_cost = priority * user_salary if user_salary else 0
            
            tasks_data.append({
                'id': task.id,
                'title': task.title,
                'assigned_to': assigned_to.get_full_name() if assigned_to else '',
                'priority': priority,
                'priority_cost': user_salary,
                'task_cost': task_cost,
                'deadline': str(task.deadline) if task.deadline else '',
            })
        
        # Calculate totals
        total_income = sum(e['amount'] for e in entries_data if e['entry_type'] == 'income')
        total_expense = sum(e['amount'] for e in entries_data if e['entry_type'] == 'expense')
        total_salary_cost = sum(t['task_cost'] for t in tasks_data)
        total_cost = total_expense + total_salary_cost
        net = total_income - total_cost
        
        return JsonResponse({
            'project': {
                'id': project.id,
                'title': project.title,
            },
            'entries': entries_data,
            'tasks': tasks_data,
            'totals': {
                'income': total_income,
                'expense': total_expense,
                'salary_cost': total_salary_cost,
                'total_cost': total_cost,
                'net': net,
            }
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in get_project_details: {str(e)}", exc_info=True)
        return JsonResponse({'error': f'خطا در بارگذاری داده‌ها: {str(e)}'}, status=500)


def get_project_entries(request):
    """Get financial entries (income or expense) for a specific project from beginning"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
    
    if not user.has_access_to_sensitive_data:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)
    
    user = request.user
    user_org = user.org
    
    if not user_org and not user.is_superuser:
        return JsonResponse({'error': 'سازمان یافت نشد'}, status=400)
    
    try:
        # Get project_id and entry_type from request
        project_id = request.GET.get('project_id', None)
        entry_type = request.GET.get('entry_type', None)  # 'income' or 'expense'
        
        if not project_id:
            return JsonResponse({'error': 'شناسه پروژه ارسال نشد'}, status=400)
        
        if entry_type not in ['income', 'expense']:
            return JsonResponse({'error': 'نوع ورودی نامعتبر است'}, status=400)
        
        try:
            project_id = int(project_id)
        except ValueError:
            return JsonResponse({'error': 'شناسه پروژه نامعتبر است'}, status=400)
        
        # Check if user is project manager (has created any projects)
        is_project_manager = Project.objects.filter(created_by=user).exists()
        
        # Check if user has access to this project
        if user.is_superuser:
            project = Project.objects.filter(id=project_id).first()
        elif user.is_main_manager:
            project = Project.objects.filter(id=project_id, created_by__org=user_org).first()
        elif is_project_manager:
            # Project manager: their projects + invited projects
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) & 
                (Q(created_by=user) | Q(invited_users=user))
            ).distinct().first()
        else:
            # Regular user: only invited projects
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) & Q(invited_users=user)
            ).distinct().first()
        
        if not project:
            return JsonResponse({'error': 'پروژه یافت نشد یا دسترسی ندارید'}, status=404)
        
        # Get date filters from request (if provided)
        date_from = request.GET.get('date_from', None)
        date_to = request.GET.get('date_to', None)
        period = request.GET.get('period', 'month')
        
        # Check if user is project manager (has created any projects) - already checked above
        # Get financial entries based on user role
        if user.is_superuser or user.is_main_manager:
            # Superuser/Main Manager: all entries from this project
            entries_qs = FinancialEntry.objects.filter(
                project_id=project_id,
                entry_type=entry_type,
                pm_status='approved'
            )
        elif is_project_manager:
            # Project manager: 
            # - If project is created by user: see all entries
            # - If project is invited: see only entries they created
            if project.created_by == user:
                entries_qs = FinancialEntry.objects.filter(
                    project_id=project_id,
                    entry_type=entry_type,
                    pm_status='approved'
                )
            else:
                # Invited project: only entries they created
                entries_qs = FinancialEntry.objects.filter(
                    project_id=project_id,
                    entry_type=entry_type,
                    created_by=user,
                    pm_status='approved'
                )
        else:
            # Regular user: only entries they created
            entries_qs = FinancialEntry.objects.filter(
                project_id=project_id,
                entry_type=entry_type,
                created_by=user,
                pm_status='approved'
            )
        
        # Apply date filters if provided
        if period == 'custom' and date_from:
            try:
                import jdatetime
                date_parts = date_from.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_from_jalali = basejdatetime.date(year, month, day)
                    entries_qs = entries_qs.filter(date__gte=date_from_jalali)
            except (ValueError, IndexError):
                pass
        
        if period == 'custom' and date_to:
            try:
                import jdatetime
                date_parts = date_to.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_to_jalali = basejdatetime.date(year, month, day)
                    entries_qs = entries_qs.filter(date__lte=date_to_jalali)
            except (ValueError, IndexError):
                pass
        
        if period == 'month':
            # For month period, use Jalali calendar
            import jdatetime
            today = datetime.now().date()
            today_jalali = jdatetime.date.fromgregorian(date=today)
            first_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
            
            # Calculate last day of current Jalali month
            if today_jalali.month == 12:
                last_of_month_jalali = jdatetime.date(today_jalali.year + 1, 1, 1) - timedelta(days=1)
            else:
                last_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1) - timedelta(days=1)
            
            entries_qs = entries_qs.filter(date__gte=first_of_month_jalali, date__lte=last_of_month_jalali)
        
        # Order and optimize query - use values() to avoid recursion
        entries_qs = entries_qs.values(
            'id', 'title', 'entry_type', 'amount', 'date', 'description', 
            'pm_status', 'admin_status', 
            'created_by__first_name', 'created_by__last_name', 'created_by__username'
        ).order_by('-date', '-created_at')
        
        # Prepare entries data
        entries_data = []
        total_amount = 0
        
        for entry in entries_qs:
            # Convert date to Jalali
            entry_date = entry.get('date')
            if entry_date:
                try:
                    # jDateField returns jdatetime.date object when accessed via values()
                    # Check if it's a jdatetime.date object (has togregorian method)
                    if hasattr(entry_date, 'togregorian'):
                        # It's already a jdatetime.date, format directly
                        date_str = entry_date.strftime('%Y/%m/%d')
                    else:
                        # It's a gregorian date or string, try to convert
                        try:
                            from jalali_date import date2jalali
                            if isinstance(entry_date, str):
                                # Parse string date if needed
                                date_str = entry_date
                            else:
                                date_str = date2jalali(entry_date).strftime('%Y/%m/%d')
                        except:
                            date_str = str(entry_date)
                except Exception as e:
                    date_str = str(entry_date) if entry_date else ''
            else:
                date_str = ''
            
            # Get entry type display
            entry_type_display = 'درآمد' if entry.get('entry_type') == 'income' else 'هزینه'
            
            # Get created_by name
            first_name = entry.get('created_by__first_name', '') or ''
            last_name = entry.get('created_by__last_name', '') or ''
            username = entry.get('created_by__username', '') or ''
            created_by_name = f"{first_name} {last_name}".strip() or username
            
            entries_data.append({
                'id': entry.get('id'),
                'title': entry.get('title', ''),
                'entry_type': entry.get('entry_type'),
                'entry_type_display': entry_type_display,
                'amount': entry.get('amount', 0),
                'date': date_str,
                'description': entry.get('description') or '',
                'created_by': created_by_name,
                'pm_status': entry.get('pm_status'),
                'admin_status': entry.get('admin_status'),
            })
            total_amount += entry.get('amount', 0)
        
        return JsonResponse({
            'project': {
                'id': project.id,
                'title': project.title,
            },
            'entry_type': entry_type,
            'entry_type_display': 'درآمد' if entry_type == 'income' else 'هزینه',
            'entries': entries_data,
            'total_amount': total_amount,
            'count': len(entries_data)
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in get_project_entries: {str(e)}", exc_info=True)
        return JsonResponse({'error': f'خطا در بارگذاری داده‌ها: {str(e)}'}, status=500)


def get_project_approved_work_details(request):
    """Get approved work-hour details by user for a specific project"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)

    user = request.user
    user_org = user.org

    if not user.has_access_to_sensitive_data:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)

    if not user_org and not user.is_superuser:
        return JsonResponse({'error': 'سازمان یافت نشد'}, status=400)

    try:
        project_id = request.GET.get('project_id', None)
        if not project_id:
            return JsonResponse({'error': 'شناسه پروژه ارسال نشد'}, status=400)

        try:
            project_id = int(project_id)
        except ValueError:
            return JsonResponse({'error': 'شناسه پروژه نامعتبر است'}, status=400)

        date_from = request.GET.get('date_from', None)
        date_to = request.GET.get('date_to', None)
        period = request.GET.get('period', 'month')

        today = datetime.now().date()
        if period == 'month':
            today_jalali = jdatetime.date.fromgregorian(date=today)
            first_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
            if today_jalali.month == 12:
                last_of_month_jalali = jdatetime.date(today_jalali.year + 1, 1, 1) - timedelta(days=1)
            else:
                last_of_month_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1) - timedelta(days=1)
            date_from = first_of_month_jalali.togregorian()
            date_to = last_of_month_jalali.togregorian()
        elif period == 'all':
            date_from = None
            date_to = None

        if date_from and isinstance(date_from, str):
            try:
                date_parts = date_from.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_from = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_from = None
            except (ValueError, IndexError):
                date_from = None

        if date_to and isinstance(date_to, str):
            try:
                date_parts = date_to.split('/')
                if len(date_parts) == 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                    date_to = basejdatetime.date(year, month, day).togregorian()
                else:
                    date_to = None
            except (ValueError, IndexError):
                date_to = None

        is_project_manager = Project.objects.filter(created_by=user).exists()

        if user.is_superuser:
            project = Project.objects.filter(id=project_id).first()
        elif user.is_main_manager:
            project = Project.objects.filter(id=project_id, created_by__org=user_org).first()
        elif is_project_manager:
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) &
                (Q(created_by=user) | Q(invited_users=user))
            ).distinct().first()
        else:
            project = Project.objects.filter(
                Q(id=project_id, created_by__org=user_org) & Q(invited_users=user)
            ).distinct().first()

        if not project:
            return JsonResponse({'error': 'پروژه یافت نشد یا دسترسی ندارید'}, status=404)

        if user.is_superuser:
            base_tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            )
        elif user.is_main_manager:
            base_tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            )
        elif is_project_manager:
            if project.created_by == user:
                base_tasks_qs = WorkTask.objects.filter(
                    project_id=project_id,
                    assigned_to__isnull=False,
                    status='done'
                )
            else:
                base_tasks_qs = WorkTask.objects.filter(
                    project_id=project_id,
                    assigned_to__isnull=False,
                    status='done'
                ).filter(Q(assigned_to=user) | Q(created_by=user))
        else:
            base_tasks_qs = WorkTask.objects.filter(
                project_id=project_id,
                assigned_to__isnull=False,
                status='done'
            ).filter(Q(assigned_to=user) | Q(created_by=user))

        base_tasks_qs = base_tasks_qs.exclude(status='deleted')

        if date_from:
            base_tasks_qs = base_tasks_qs.filter(done_at__date__gte=date_from)
        if date_to:
            base_tasks_qs = base_tasks_qs.filter(done_at__date__lte=date_to)

        approved_tasks_qs = base_tasks_qs.filter(
            pm_status='approved'
        ).exclude(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        )
        pending_tasks_qs = base_tasks_qs.filter(
            pm_status__in=['open', 'pending']
        ).exclude(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        )

        def calculate_task_costs_by_user(tasks_queryset):
            users_data = {}
            tasks_data = list(tasks_queryset.values_list(
                'assigned_to_id', 'priority', 'deadline',
                'assigned_to__first_name', 'assigned_to__last_name',
                'assigned_to__username'
            ))

            if tasks_data:
                user_ids = set([task[0] for task in tasks_data if task[0]])
                if user_ids:
                    users_dict = {u.id: u for u in User.objects.filter(id__in=user_ids)}
                else:
                    users_dict = {}

                user_date_pairs = []
                task_index_map = []

                for idx, task_data_item in enumerate(tasks_data):
                    assigned_to_id = task_data_item[0]
                    priority = task_data_item[1]
                    deadline = task_data_item[2]
                    first_name = task_data_item[3]
                    last_name = task_data_item[4]
                    username = task_data_item[5]

                    if not assigned_to_id or not priority or not deadline:
                        continue
                    if assigned_to_id not in users_dict:
                        continue

                    user_date_pairs.append((assigned_to_id, deadline))
                    task_index_map.append((idx, assigned_to_id, priority, first_name, last_name, username))

                salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(user_date_pairs, users_dict)

                import logging
                try:
                    from jalali_date import date2jalali
                except Exception:
                    date2jalali = None
                logger = logging.getLogger(__name__)

                for (idx, user_id, priority, first_name, last_name, username), (user_id_pair, deadline) in zip(task_index_map, user_date_pairs):
                    user_salary = salaries_dict.get((user_id_pair, deadline))
                    if user_salary is None:
                        jalali_date_str = None
                        if date2jalali and deadline:
                            try:
                                d = deadline.date() if hasattr(deadline, "date") else deadline
                                jalali_date_str = date2jalali(d).strftime('%Y/%m/%d')
                            except Exception:
                                jalali_date_str = None
                        logger.warning(
                            "Missing salary for user_id=%s username=%s date=%s jalali_date=%s",
                            user_id_pair,
                            username,
                            deadline,
                            jalali_date_str
                        )
                        user_salary = 0

                    if user_id not in users_data:
                        full_name = f"{first_name} {last_name}".strip() if first_name or last_name else username
                        users_data[user_id] = {
                            'user_id': user_id,
                            'full_name': full_name or username,
                            'username': username,
                            'total_hours': 0,
                            'total_cost': 0,
                            'tasks_count': 0,
                        }

                    users_data[user_id]['total_hours'] += priority
                    users_data[user_id]['total_cost'] += priority * user_salary
                    users_data[user_id]['tasks_count'] += 1

            users_list = list(users_data.values())
            for item in users_list:
                total_hours = item.get('total_hours') or 0
                total_cost = item.get('total_cost') or 0
                item['avg_hourly_cost'] = (total_cost / total_hours) if total_hours else 0

            users_list.sort(key=lambda x: x['total_cost'], reverse=True)
            total_hours = sum(user['total_hours'] for user in users_list)
            total_cost = sum(user['total_cost'] for user in users_list)
            total_tasks = sum(user['tasks_count'] for user in users_list)
            return users_list, total_hours, total_cost, total_tasks

        approved_users, total_hours, total_cost, approved_tasks_count = calculate_task_costs_by_user(approved_tasks_qs)
        pending_users, pending_total_hours, pending_total_cost, pending_tasks_count = calculate_task_costs_by_user(pending_tasks_qs)

        return JsonResponse({
            'project': {
                'id': project.id,
                'title': project.title,
            },
            'users': approved_users,
            'total_hours': total_hours,
            'total_cost': total_cost,
            'approved_tasks_count': approved_tasks_count,
            'unapproved_users': pending_users,
            'unapproved_total_hours': pending_total_hours,
            'unapproved_total_cost': pending_total_cost,
            'unapproved_tasks_count': pending_tasks_count,
            'count': len(approved_users),
        })

    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in get_project_approved_work_details: {str(e)}", exc_info=True)
        return JsonResponse({'error': f'خطا در بارگذاری داده‌ها: {str(e)}'}, status=500)


def _json_missing_salary_coverage_empty():
    return JsonResponse({
        'ranges': [],
        'count': 0,
        'truncated': False,
        'returned': 0,
        'users_with_gaps': 0,
    })



def _work_task_salary_date(done_at, deadline):
    if done_at:
        if isinstance(done_at, datetime):
            return done_at.date()
        if isinstance(done_at, date):
            return done_at
    return deadline



class MissingSalaryCoverageReportView(LoginRequiredMixin, SensitiveDataAccessMixin, View):
    max_ranges = 500

    def get(self, request, *args, **kwargs):
        user = request.user
        user_org = getattr(user, 'org', None)
        if not user.is_superuser and not user_org:
            return JsonResponse({'error': 'سازمان یافت نشد'}, status=400)

        is_pm = Project.objects.filter(created_by=user).exists()
        if user.is_superuser:
            projects = Project.objects.all()
        elif user.is_main_manager:
            projects = Project.objects.filter(created_by__org=user_org)
        elif is_pm:
            projects = Project.objects.filter(
                Q(created_by=user, created_by__org=user_org)
                | Q(invited_users=user, created_by__org=user_org)
            ).distinct()
        else:
            projects = Project.objects.filter(
                Q(created_by__org=user_org) & Q(invited_users=user)
            ).distinct()

        pids = list(projects.values_list('id', flat=True))
        if not pids:
            return _json_missing_salary_coverage_empty()

        tq = WorkTask.objects.filter(
            project_id__in=pids,
            assigned_to__isnull=False,
            pm_status='approved',
        ).exclude(status='deleted')
        if user_org:
            tq = tq.filter(assigned_to__org=user_org)

        uid_param = request.GET.get('user')
        if uid_param:
            try:
                fid = int(uid_param)
                if user_org and not User.objects.filter(pk=fid, org=user_org).exists():
                    return _json_missing_salary_coverage_empty()
                tq = tq.filter(assigned_to_id=fid)
            except ValueError:
                pass

        rows = list(tq.values_list(
            'assigned_to_id', 'done_at', 'deadline',
            'assigned_to__first_name', 'assigned_to__last_name', 'assigned_to__username',
        ))
        bounds = {}
        names = {}
        for uid, done_at, deadline, fn, ln, un in rows:
            sd = _work_task_salary_date(done_at, deadline)
            if not uid or not sd:
                continue
            if uid not in bounds:
                bounds[uid] = [sd, sd]
            else:
                bounds[uid][0] = min(bounds[uid][0], sd)
                bounds[uid][1] = max(bounds[uid][1], sd)
            if uid not in names:
                label = f'{fn or ""} {ln or ""}'.strip() or un or str(uid)
                names[uid] = {'full_name': label, 'username': un or ''}

        if not bounds:
            return _json_missing_salary_coverage_empty()

        uids = list(bounds.keys())
        users_by_id = {u.id: u for u in User.objects.filter(id__in=uids)}
        salary_by_uid = {uid: [] for uid in uids}
        for suid, df, dt in UserSalaryHistory.objects.filter(user_id__in=uids).values_list(
            'user_id', 'date_from', 'date_to',
        ):
            salary_by_uid[suid].append((df, dt))

        try:
            from jalali_date import date2jalali
        except Exception:
            date2jalali = None

        def to_jalali(d):
            if not d or not date2jalali:
                return ''
            try:
                return date2jalali(d).strftime('%Y/%m/%d')
            except Exception:
                return ''

        out = []
        for uid in uids:
            tmin, tmax = bounds[uid]
            w0 = tmin
            joined = user_date_joined_as_gregorian_date(users_by_id.get(uid))
            if joined:
                w0 = min(tmin, joined)
            for gs, ge in salary_history_uncovered_ranges(w0, tmax, salary_by_uid[uid]):
                meta = names.get(uid, {'full_name': str(uid), 'username': ''})
                out.append({
                    'user_id': uid,
                    'full_name': meta['full_name'],
                    'username': meta['username'],
                    'from_date': gs.isoformat(),
                    'to_date': ge.isoformat(),
                    'from_jalali': to_jalali(gs),
                    'to_jalali': to_jalali(ge),
                })

        out.sort(key=lambda x: (x['full_name'], x['from_date'], x['to_date']))
        n = len(out)
        return JsonResponse({
            'ranges': out[: self.max_ranges],
            'count': n,
            'truncated': n > self.max_ranges,
            'returned': min(n, self.max_ranges),
            'users_with_gaps': len({r['user_id'] for r in out}),
        })



# ==================== User Salary History ====================
class UserSalaryHistoryListView(LoginRequiredMixin, SensitiveDataAccessMixin, generic.ListView):
    model = UserSalaryHistory
    template_name = 'finance/salary_history/list.html'
    context_object_name = 'salary_history'
    paginate_by = 20
    
    def get_queryset(self):
        qs = UserSalaryHistory.objects.all().select_related('user')
        ru = self.request.user
        if not (ru.is_superuser and not ru.org_id):
            qs = qs.filter(user__org=ru.org) if ru.org else qs.none()
        uid = self.request.GET.get('user')
        if uid:
            try:
                qs = qs.filter(user_id=int(uid))
            except ValueError:
                pass
        return qs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['all_users'] = users_queryset_for_salary_history_admin(self.request.user)

        context['selected_user_id'] = self.request.GET.get('user', None)
        # Add empty form to context for add modal
        from .forms import UserSalaryHistoryForm
        context['form'] = UserSalaryHistoryForm(request_user=self.request.user)
        return context


class UserSalaryHistoryCreateView(LoginRequiredMixin, SensitiveDataAccessMixin, SuccessMessageMixin, generic.CreateView):
    model = UserSalaryHistory
    form_class = UserSalaryHistoryForm
    template_name = 'finance/salary_history/list.html'
    success_message = 'تاریخچه حقوق با موفقیت ثبت شد'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['all_users'] = users_queryset_for_salary_history_admin(self.request.user)
        context['selected_user_id'] = self.request.GET.get('user', None)
        # Always pass form to context for error display
        context['form'] = self.get_form()
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request_user'] = self.request.user
        return kwargs
    
    def get_success_url(self):
        base_url = reverse('finance:salary-history-list')
        query = self.request.GET.urlencode()
        return f"{base_url}?{query}" if query else base_url
    
    def form_valid(self, form):
        try:
            instance = form.instance
            # Dates are already converted in form.clean_date_from() and form.clean_date_to()
            # Save the instance
            instance.save()
            messages.success(self.request, self.success_message)
            return redirect(self.get_success_url())
        except Exception as e:
            # Catch any unexpected errors
            messages.error(self.request, f'خطا در ایجاد تاریخچه حقوق: {str(e)}')
            return self.form_invalid(form)


class UserSalaryHistoryUpdateView(LoginRequiredMixin, SensitiveDataAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = UserSalaryHistory
    form_class = UserSalaryHistoryForm
    template_name = 'finance/salary_history/list.html'
    success_message = 'تاریخچه حقوق با موفقیت به‌روزرسانی شد'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['all_users'] = users_queryset_for_salary_history_admin(self.request.user)
        context['selected_user_id'] = self.request.GET.get('user', None)
        # Always pass form to context for error display
        context['form'] = self.get_form()
        return context
    
    def get_success_url(self):
        base_url = reverse('finance:salary-history-list')
        query = self.request.GET.urlencode()
        return f"{base_url}?{query}" if query else base_url
    
    def form_valid(self, form):
        try:
            instance = form.instance
            # Dates are already converted in form.clean_date_from() and form.clean_date_to()
            # Save the instance
            instance.save()
            messages.success(self.request, self.success_message)
            return redirect(self.get_success_url())
        except Exception as e:
            # Catch any unexpected errors
            messages.error(self.request, f'خطا در ویرایش تاریخچه حقوق: {str(e)}')
            return self.form_invalid(form)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request_user'] = self.request.user
        if self.object:
            # Convert gregorian dates to Jalali string format for form
            # DateField stores as gregorian date in DB
            from jalali_date import date2jalali
            if self.object.date_from:
                date_from_str = date2jalali(self.object.date_from).strftime("%Y/%m/%d")
            else:
                date_from_str = ''
            
            if self.object.date_to:
                date_to_str = date2jalali(self.object.date_to).strftime("%Y/%m/%d")
            else:
                date_to_str = ''
            
            kwargs['initial'] = {
                'date_from': date_from_str,
                'date_to': date_to_str,
            }
        return kwargs


class UserSalaryHistoryDeleteView(LoginRequiredMixin, SensitiveDataAccessMixin, SuccessMessageMixin, View):
    model = UserSalaryHistory
    success_message = 'تاریخچه حقوق با موفقیت حذف شد'
    
    def post(self, request, *args, **kwargs):
        try:
            salary_history = UserSalaryHistory.objects.get(pk=kwargs['pk'])
            salary_history.delete()
            messages.success(request, self.success_message)
        except UserSalaryHistory.DoesNotExist:
            messages.error(request, 'تاریخچه حقوق مورد نظر یافت نشد')
        except Exception as e:
            messages.error(request, f'خطا در حذف تاریخچه حقوق: {str(e)}')
        
        return redirect('finance:salary-history-list')
    
    def get(self, request, *args, **kwargs):
        # Redirect GET requests to list page (since we use modal for confirmation)
        return redirect('finance:salary-history-list')


# ==================== Pre Invoice ====================
class PreInvoiceListView(LoginRequiredMixin, ContentCreatorAccessMixin, generic.ListView):
    model = PreInvoice
    template_name = 'finance/pre_invoices/list.html'
    context_object_name = 'invoices'
    paginate_by = 10

    def _get_current_jalali_month_bounds(self):
        today_jalali = jdatetime.date.today()
        start_jalali = jdatetime.date(today_jalali.year, today_jalali.month, 1)
        if today_jalali.month == 12:
            next_month_start_jalali = jdatetime.date(today_jalali.year + 1, 1, 1)
        else:
            next_month_start_jalali = jdatetime.date(today_jalali.year, today_jalali.month + 1, 1)
        end_jalali = next_month_start_jalali - timedelta(days=1)
        return start_jalali, end_jalali

    def _jalali_date_to_string(self, jalali_date):
        return f'{jalali_date.year:04d}/{jalali_date.month:02d}/{jalali_date.day:02d}'

    def get(self, request, **kwargs):
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        
        page_param = request.GET.get('page', None)
        if page_param is not None:
            queryset = self.get_queryset()
            paginator = Paginator(queryset, self.paginate_by)
            if paginator.num_pages == 0:
                params = request.GET.copy()
                params.pop('page', None)
                url = request.path
                if params:
                    url = f"{url}?{params.urlencode()}"
                if is_ajax:
                    return JsonResponse({'html': '', 'pagination': '', 'count': 0, 'modals': ''})
                return HttpResponseRedirect(url)
            try:
                requested_page = int(page_param)
            except (TypeError, ValueError):
                requested_page = 1
            if requested_page < 1:
                requested_page = 1
            if requested_page > paginator.num_pages:
                params = request.GET.copy()
                params['page'] = paginator.num_pages
                if is_ajax:
                    request.GET = params
                else:
                    return HttpResponseRedirect(f"{request.path}?{params.urlencode()}")
        
        response = super().get(request, **kwargs)
        
        if is_ajax:
            context = self.get_context_data()
            html_content = render(request, 'finance/pre_invoices/invoice_cards.html', {
                'invoices': context['invoices']
            }).content.decode('utf-8')
            summary_html = render(request, 'finance/pre_invoices/summary_bar.html', {
                'total_filtered_receivable': context.get('total_filtered_receivable', 0),
                'total_filtered_paid': context.get('total_filtered_paid', 0),
                'total_filtered_unpaid': context.get('total_filtered_unpaid', 0),
            }).content.decode('utf-8')
            
            pagination_html = ''
            page_obj = context.get('page_obj')
            if page_obj and hasattr(page_obj, 'paginator'):
                paginator = page_obj.paginator
                if paginator.num_pages > 1:
                    pagination_html = render(request, 'finance/pre_invoices/pagination.html', {
                        'page_obj': page_obj
                    }).content.decode('utf-8')
            
            modals_html = render(request, 'finance/pre_invoices/delete_modals.html', {
                'invoices': context['invoices']
            }).content.decode('utf-8')
            
            count = page_obj.paginator.count if page_obj and hasattr(page_obj, 'paginator') else 0
            
            return JsonResponse({
                'html': html_content,
                'summary': summary_html,
                'pagination': pagination_html,
                'count': count,
                'modals': modals_html
            })
        
        return response

    def get_queryset(self):
        user = self.request.user
        qs = get_preinvoice_queryset(user)
        
        search = self.request.GET.get('search', None)
        if search:
            qs = qs.filter(
                Q(proforma_invoice_number__icontains=search) |
                Q(invoice_number__icontains=search) |
                Q(invoice_title__icontains=search) |
                Q(client_company__icontains=search)
            )
        
        project_id = self.request.GET.get('project', None)
        if project_id:
            qs = qs.filter(project_id=project_id)
        
        payment_status = self.request.GET.get('payment_status', None)
        if payment_status and payment_status not in ('all', '0'):
            qs = qs.filter(payment_status=payment_status)
        
        date_from = self.request.GET.get('date_from', None)
        date_to = self.request.GET.get('date_to', None)

        if not date_from and not date_to:
            default_start_jalali, default_end_jalali = self._get_current_jalali_month_bounds()
            qs = qs.filter(
                invoice_date__gte=default_start_jalali.togregorian(),
                invoice_date__lte=default_end_jalali.togregorian(),
            )
        else:
            if date_from:
                try:
                    year, month, day = map(int, date_from.split('/'))
                    date_from_obj = basejdatetime.date(year, month, day).togregorian()
                    qs = qs.filter(invoice_date__gte=date_from_obj)
                except:
                    pass

            if date_to:
                try:
                    year, month, day = map(int, date_to.split('/'))
                    date_to_obj = basejdatetime.date(year, month, day).togregorian()
                    qs = qs.filter(invoice_date__lte=date_to_obj)
                except:
                    pass
        
        return qs.select_related('project', 'created_by', 'org').order_by('-invoice_date', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = getattr(user, 'org', None)
        params = self.request.GET.copy()
        params.pop('page', None)
        context['querystring_without_page'] = params.urlencode()
        
        # Add objects count
        page_obj = context.get('page_obj')
        if page_obj and hasattr(page_obj, 'paginator'):
            context["objects_count"] = page_obj.paginator.count
        else:
            context["objects_count"] = self.get_queryset().count()
        
        if user_org or user.is_superuser:
            context["all_projects"] = get_preinvoice_projects_queryset(user)
        else:
            context["all_projects"] = Project.objects.none()
        
        context["fiscal_year_choices"] = PreInvoice.FISCAL_YEAR_CHOICES
        context["official_type_choices"] = PreInvoice.OFFICIAL_TYPE_CHOICES

        filtered_qs = self.get_queryset()
        totals = filtered_qs.aggregate(
            total_receivable=Sum('receivable_amount'),
            total_paid=Sum('receivable_amount', filter=Q(payment_status='paid', finance_status='approved')),
            total_unpaid=Sum('receivable_amount', filter=Q(finance_status__in=['open', 'rejected'])),
        )
        context['total_filtered_receivable'] = totals.get('total_receivable') or 0
        context['total_filtered_paid'] = totals.get('total_paid') or 0
        context['total_filtered_unpaid'] = totals.get('total_unpaid') or 0


        default_start_jalali, default_end_jalali = self._get_current_jalali_month_bounds()
        default_month_date_from = self._jalali_date_to_string(default_start_jalali)
        default_month_date_to = self._jalali_date_to_string(default_end_jalali)

        selected_date_from = self.request.GET.get('date_from', '')
        selected_date_to = self.request.GET.get('date_to', '')
        if not selected_date_from and not selected_date_to:
            selected_date_from = default_month_date_from
            selected_date_to = default_month_date_to

        context["selected_date_from"] = selected_date_from
        context["selected_date_to"] = selected_date_to
        context["default_month_date_from"] = default_month_date_from
        context["default_month_date_to"] = default_month_date_to
        return context


class PreInvoiceCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.CreateView):
    model = PreInvoice
    form_class = PreInvoiceForm
    template_name = 'finance/pre_invoices/list.html'
    success_message = 'پیش فاکتور جدید ثبت شد'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = getattr(user, 'org', None)
        context["all_projects"] = get_preinvoice_projects_queryset(user)
        context['form'] = kwargs.get('form') or self.get_form()
        context["fiscal_year_choices"] = PreInvoice.FISCAL_YEAR_CHOICES
        context["official_type_choices"] = PreInvoice.OFFICIAL_TYPE_CHOICES
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def get_success_url(self):
        url = reverse('finance:pre-invoices')
        query = self.request.GET.urlencode()
        return f"{url}?{query}" if query else url
    
    def form_valid(self, form):
        try:
            instance = form.instance
            instance.created_by = self.request.user
            assign_org_from_user(
                instance,
                self.request.user,
                project=form.cleaned_data.get('project'),
            )
            instance.save()
            messages.success(self.request, self.success_message)
            return redirect(self.get_success_url())
        except Exception as e:
            messages.error(self.request, f'خطا در ایجاد پیش فاکتور: {str(e)}')
            return self.form_invalid(form)


class PreInvoiceUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = PreInvoice
    form_class = PreInvoiceForm
    template_name = 'finance/pre_invoices/list.html'
    success_message = 'پیش فاکتور ویرایش شد'

    def _is_ajax(self) -> bool:
        return self.request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_org = getattr(user, 'org', None)
        context["all_projects"] = get_preinvoice_projects_queryset(user)
        context['form'] = kwargs.get('form') or self.get_form()
        context["fiscal_year_choices"] = PreInvoice.FISCAL_YEAR_CHOICES
        context["official_type_choices"] = PreInvoice.OFFICIAL_TYPE_CHOICES
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        return get_preinvoice_queryset(self.request.user)
    
    def get_success_url(self):
        url = reverse('finance:pre-invoices')
        query = self.request.GET.urlencode()
        return f"{url}?{query}" if query else url
    
    def form_valid(self, form):
        is_ajax = self._is_ajax()
        try:
            user = self.request.user
            is_finance_authority = bool(
                getattr(user, 'is_finance_manager', False)
            )
            finance_reset = False
            # If a non-finance user actually changed something, drop any
            # previous finance approval/rejection so finance reviews it again.
            if not is_finance_authority and form.has_changed():
                instance = form.instance
                if instance.finance_status != 'open':
                    instance.finance_status = 'open'
                    instance.finance_status_updated_at = None
                    finance_reset = True

            assign_org_from_user(
                form.instance,
                user,
                project=form.cleaned_data.get('project'),
            )
            form.save()
            if finance_reset:
                messages.info(
                    self.request,
                    'به دلیل ویرایش پیش فاکتور توسط کاربر غیر مالی، وضعیت تایید مالی به حالت در انتظار بررسی بازگشت.',
                )
            messages.success(self.request, self.success_message)
            if is_ajax:
                return JsonResponse({'success': True, 'finance_reset': finance_reset})
            return redirect(self.get_success_url())
        except Exception as e:
            messages.error(self.request, f'خطا در ویرایش پیش فاکتور: {str(e)}')
            if is_ajax:
                return JsonResponse({'error': f'خطا در ویرایش پیش فاکتور: {str(e)}'}, status=500)
            return self.form_invalid(form)

    def form_invalid(self, form):
        if self._is_ajax():
            errors = {field: [str(msg) for msg in msgs] for field, msgs in form.errors.items()}
            return JsonResponse({'errors': errors}, status=400)
        return super().form_invalid(form)


class PreInvoiceDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    """Delete pre invoice - only for superusers"""
    
    def dispatch(self, request, *args, **kwargs):
        # Check access
        user = request.user
        if not (user.is_manager or user.is_main_manager or user.is_superuser):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'دسترسی ندارید', 'success': False}, status=403)
            from django.shortcuts import render
            return render(request, 'error_pages/page_403.html', status=403)
        return super().dispatch(request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            return JsonResponse({'error': 'دسترسی ندارید', 'success': False}, status=403)
        
        try:
            invoice = get_preinvoice_queryset(request.user).get(pk=kwargs['pk'])
            invoice_id = invoice.pk
            invoice.delete()
            return JsonResponse({
                'success': True,
                'message': 'پیش فاکتور با موفقیت حذف شد',
                'invoice_id': invoice_id
            })
        except PreInvoice.DoesNotExist:
            return JsonResponse({'error': 'پیش فاکتور یافت نشد', 'success': False}, status=404)
        except Exception as e:
            return JsonResponse({'error': f'خطا در حذف: {str(e)}', 'success': False}, status=500)


def _fiscal_year_for_api(value):
    """Return fiscal_year as Western digits so edit modal select can match option values."""
    if value is None or not isinstance(value, str):
        return value or ''
    s = value.strip()
    if not s:
        return s
    persian = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')
    arabic = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    return s.translate(persian).translate(arabic)


class PreInvoiceGetDataView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    """View to get invoice data as JSON for edit modal"""
    def get(self, request, pk):
        try:
            invoice = get_preinvoice_queryset(request.user).get(pk=pk)
            if invoice.created_by != request.user and not request.user.is_superuser and not request.user.is_main_manager:
                return JsonResponse({'error': 'شما دسترسی به این رکورد ندارید'}, status=403)
            
            try:
                if invoice.invoice_date:
                    if hasattr(invoice.invoice_date, 'togregorian'):
                        date_shamsi = invoice.invoice_date.strftime("%Y/%m/%d")
                    else:
                        date_shamsi = invoice.get_invoice_date() or ''
                else:
                    date_shamsi = ''
            except Exception:
                try:
                    date_shamsi = invoice.get_invoice_date() or ''
                except:
                    date_shamsi = ''
            
            return JsonResponse({
                'id': invoice.id,
                'proforma_invoice_number': invoice.proforma_invoice_number,
                'invoice_number': invoice.invoice_number or '',
                'invoice_date': date_shamsi,
                'fiscal_year': _fiscal_year_for_api(invoice.fiscal_year),
                'official_type': invoice.official_type or 'official',
                'invoice_title': invoice.invoice_title,
                'client_company': invoice.client_company,
                'amount': invoice.amount,
                'tax_deducted': invoice.tax_deducted if invoice.tax_deducted is not None else '',
                'performance_bond_insurance': invoice.performance_bond_insurance if invoice.performance_bond_insurance is not None else '',
                'vat': invoice.vat,
                'invoice_amount_with_vat': invoice.invoice_amount_with_vat,
                'receivable_amount': invoice.receivable_amount,
                'insurance': invoice.insurance if invoice.insurance is not None else '',
                'taxpayer_system_details': invoice.taxpayer_system_details or '',
                'physical_copy_status': invoice.physical_copy_status,
                'letter_number': invoice.letter_number or '',
                'project_id': invoice.project.id,
                'payment_status': invoice.payment_status,
                'finance_status': invoice.finance_status,
                'org_name': str(invoice.org) if invoice.org else '',
                'payment_completed_at': (
                    invoice.payment_completed_at.strftime('%Y/%m/%d')
                    if getattr(invoice, 'payment_completed_at', None) and hasattr(invoice.payment_completed_at, 'strftime')
                    else ''
                ),
            })
        except PreInvoice.DoesNotExist:
            return JsonResponse({'error': 'رکورد یافت نشد'}, status=404)
        except Exception as e:
            return JsonResponse({'error': f'خطا: {str(e)}'}, status=500)


class PreInvoiceFinanceStatusUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def post(self, request, pk):
        if not (request.user.is_finance_manager or request.user.is_superuser or request.user.is_main_manager):
            return JsonResponse({'error': 'شما دسترسی به تایید مالی ندارید'}, status=403)
        try:
            invoice = get_preinvoice_queryset(request.user).get(pk=pk)
        except PreInvoice.DoesNotExist:
            return JsonResponse({'error': 'پیش فاکتور یافت نشد'}, status=404)

        status_value = request.POST.get('finance_status')
        if status_value not in ('approved', 'rejected'):
            return JsonResponse({'error': 'وضعیت مالی نامعتبر است'}, status=400)

        if invoice.payment_status != 'paid':
            return JsonResponse({'error': 'فقط فاکتورهای پرداخت‌شده قابل تایید مالی هستند'}, status=400)

        invoice.finance_status = status_value
        invoice.finance_status_updated_at = timezone.now()
        invoice.save(update_fields=['finance_status', 'finance_status_updated_at', 'updated_at'])

        return JsonResponse({
            'success': True,
            'finance_status': invoice.finance_status,
            'message': 'وضعیت مالی با موفقیت ثبت شد',
        })


class FinancialEntryExportExcelView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def get(self, request):
        view = FinancialEntryListView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset().select_related(
            'project',
            'account',
            'to_account',
            'created_by',
            'project_manager',
            'awaiting_approval_user',
        ).prefetch_related('labels')

        def _user_display(user):
            if not user:
                return ''
            return user.get_full_name() or user.username

        def _dt_display(dt):
            if not dt:
                return ''
            return datetime2jalali(dt).strftime('%Y/%m/%d %H:%M')

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = [
            'شناسه',
            'شناسه پروژه',
            'عنوان',
            'پروژه',
            'نوع ورودی',
            'کد نوع ورودی',
            'نوع رسمی/غیررسمی',
            'کد نوع رسمی',
            'شماره فاکتور',
            'مبلغ (ریال)',
            'تاریخ',
            'توضیحات',
            'از حساب',
            'شناسه از حساب',
            'به حساب',
            'شناسه به حساب',
            'تگ‌ها',
            'شناسه تگ‌ها',
            'وضعیت مدیر پروژه',
            'کد وضعیت مدیر پروژه',
            'وضعیت مدیر کل',
            'کد وضعیت مدیر کل',
            'توضیحات ادمین',
            'تاریخ ثبت وضعیت مدیر پروژه',
            'تاریخ ثبت وضعیت مدیر کل',
            'ایجاد توسط',
            'مدیر پروژه',
            'در انتظار تایید',
            'تاریخ ایجاد',
            'تاریخ ویرایش',
        ]
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, entry in enumerate(qs, start=1):
            label_list = list(entry.labels.all())
            labels_titles = ', '.join(label.title for label in label_list)
            label_ids = ','.join(str(label.pk) for label in label_list)
            row = [
                entry.id,
                entry.project_id or '',
                entry.title or '',
                entry.project.title if entry.project else '',
                entry.get_entry_type_display() if entry.entry_type else '',
                entry.entry_type or '',
                entry.get_official_type_display() if entry.official_type else '',
                entry.official_type or '',
                entry.invoice_number or '',
                entry.amount or '',
                entry.get_date_shamsi() or '',
                entry.description or '',
                entry.account.title if entry.account else '',
                entry.account_id or '',
                entry.to_account.title if entry.to_account else '',
                entry.to_account_id or '',
                labels_titles,
                label_ids,
                entry.get_pm_status_display() if entry.pm_status else '',
                entry.pm_status or '',
                entry.get_admin_status_display() if entry.admin_status else '',
                entry.admin_status or '',
                entry.admin_description or '',
                _dt_display(entry.pm_status_updated_at),
                _dt_display(entry.admin_status_updated_at),
                _user_display(entry.created_by),
                _user_display(entry.project_manager),
                _user_display(entry.awaiting_approval_user),
                _dt_display(entry.created_at),
                _dt_display(entry.updated_at),
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="financial_entries_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class FinancialEntryImportTemplateDownloadView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def get(self, request):
        from .financial_entry_excel_import import build_import_template_response

        return build_import_template_response(request.user)


class FinancialEntryImportView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    template_name = "finance/financial_entries/import.html"

    def _page_context(self, request, **extra):
        from .financial_entry_excel_import import build_import_reference_context

        ctx = build_import_reference_context(request.user)
        ctx.update(extra)
        return ctx

    def get(self, request):
        from .financial_entry_excel_import import get_pending_payloads

        pending = get_pending_payloads(request)
        return render(
            request,
            self.template_name,
            self._page_context(request, pending_count=len(pending) if pending else 0),
        )

    def post(self, request):
        from .financial_entry_excel_import import (
            MAX_UPLOAD_BYTES,
            clear_import_session,
            parse_uploaded_excel,
            store_payloads_in_session,
        )

        f = request.FILES.get("excel_file")
        if not f:
            messages.error(request, "فایل اکسل انتخاب نشده است.")
            return redirect("finance:financial-entry-import")
        if f.size > MAX_UPLOAD_BYTES:
            messages.error(
                request,
                f"حجم فایل بیشتر از حد مجاز ({MAX_UPLOAD_BYTES // (1024 * 1024)} مگابایت) است.",
            )
            return redirect("finance:financial-entry-import")
        try:
            raw = f.read()
            preview = parse_uploaded_excel(raw, request.user)
        except ValueError as ve:
            messages.error(request, str(ve))
            return redirect("finance:financial-entry-import")
        except Exception as exc:  # noqa: BLE001
            messages.error(request, f"خطا در پردازش فایل: {exc}")
            return redirect("finance:financial-entry-import")

        if preview["all_valid"]:
            store_payloads_in_session(request, preview["payloads"])
        else:
            clear_import_session(request)

        return render(
            request,
            self.template_name,
            self._page_context(
                request,
                preview_rows=preview["rows"],
                all_valid=preview["all_valid"],
                valid_count=preview["valid_count"],
                error_count=preview["error_count"],
                pending_count=len(preview["payloads"]) if preview["all_valid"] else 0,
            ),
        )


class FinancialEntryImportConfirmView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def post(self, request):
        from .financial_entry_excel_import import commit_financial_entries_from_session

        n, errs = commit_financial_entries_from_session(request)
        if errs:
            for e in errs:
                messages.error(request, e)
            return redirect("finance:financial-entry-import")
        messages.success(request, f"تعداد {n} ورودی مالی با موفقیت در پایگاه داده ثبت شد.")
        return redirect(reverse("finance:financial-entries"))


class FinancialAccountExportExcelView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    def get(self, request):
        view = FinancialAccountListView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset().select_related('holder_user', 'org')

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = [
            'شناسه', 'عنوان', 'نوع حساب', 'شماره حساب', 'صاحب حساب/تنخواه‌گردان',
            'سازمان', 'توضیحات', 'وضعیت', 'تاریخ ایجاد', 'تاریخ ویرایش'
        ]
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, account in enumerate(qs, start=1):
            created_at_str = account.created_at.strftime('%Y-%m-%d %H:%M') if account.created_at else ''
            updated_at_str = account.updated_at.strftime('%Y-%m-%d %H:%M') if account.updated_at else ''
            row = [
                account.id,
                account.title or '',
                account.get_account_type_display() if account.account_type else '',
                account.account_number or '',
                (account.holder_user.get_full_name() or account.holder_user.username) if account.holder_user else '',
                str(account.org) if account.org else '',
                account.description or '',
                'فعال' if account.is_active else 'غیرفعال',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="financial_accounts_{today}.xlsx"'
        response.write(output.getvalue())
        return response


class UserSalaryHistoryExportExcelView(LoginRequiredMixin, SensitiveDataAccessMixin, View):
    def get(self, request):
        view = UserSalaryHistoryListView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        qs = view.get_queryset()

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = [
            'شناسه', 'کاربر', 'حقوق (ریال)', 'بیمه ماهانه (ریال)', 'جمع ماهانه (ریال)',
            'از تاریخ', 'تا تاریخ', 'توضیحات', 'تاریخ ایجاد', 'تاریخ ویرایش'
        ]
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)

        for row_num, salary in enumerate(qs, start=1):
            created_at_str = salary.created_at.strftime('%Y-%m-%d %H:%M') if salary.created_at else ''
            updated_at_str = salary.updated_at.strftime('%Y-%m-%d %H:%M') if salary.updated_at else ''
            row = [
                salary.id,
                (salary.user.get_full_name() or salary.user.username) if salary.user else '',
                salary.salary or 0,
                salary.monthly_insurance or 0,
                salary.get_total_monthly_compensation(),
                salary.get_date_from_shamsi() or '',
                salary.get_date_to_shamsi() or 'فعلی',
                salary.description or '',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)

        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="salary_history_{today}.xlsx"'
        response.write(output.getvalue())
        return response


def _pre_invoice_export_queryset(request):
    """Same filter logic as PreInvoiceListView.get_queryset for export."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'دسترسی ندارید'}, status=403)

    user = request.user
    qs = get_preinvoice_queryset(user)
    search = request.GET.get('search', None)
    if search:
        qs = qs.filter(
            Q(proforma_invoice_number__icontains=search) |
            Q(invoice_number__icontains=search) |
            Q(invoice_title__icontains=search) |
            Q(client_company__icontains=search)
        )
    project_id = request.GET.get('project', None)
    if project_id:
        qs = qs.filter(project_id=project_id)
    payment_status = request.GET.get('payment_status', None)
    if payment_status and payment_status not in ('all', '0'):
        qs = qs.filter(payment_status=payment_status)
    date_from = request.GET.get('date_from', None)
    if date_from:
        try:
            year, month, day = map(int, date_from.split('/'))
            date_from_obj = basejdatetime.date(year, month, day).togregorian()
            qs = qs.filter(invoice_date__gte=date_from_obj)
        except (ValueError, TypeError):
            pass
    date_to = request.GET.get('date_to', None)
    if date_to:
        try:
            year, month, day = map(int, date_to.split('/'))
            date_to_obj = basejdatetime.date(year, month, day).togregorian()
            qs = qs.filter(invoice_date__lte=date_to_obj)
        except (ValueError, TypeError):
            pass
    return qs.select_related('project', 'created_by', 'org').order_by('-invoice_date', '-created_at')


class PreInvoiceExportExcelView(LoginRequiredMixin, ContentCreatorAccessMixin, View):
    """Export pre-invoices to Excel (all fields). Uses same filters as list or full data."""
    def get(self, request):
        qs = _pre_invoice_export_queryset(request)
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()
        header_format = workbook.add_format({'bold': True})
        headers = [
            'شناسه', 'سازمان', 'شماره پیش فاکتور', 'شماره فاکتور', 'تاریخ فاکتور', 'سال مالی', 'نوع فاکتور',
            'عنوان فاکتور', 'شرکت طرف حساب', 'مبلغ پایه (ریال)', 'مالیات کسر شده (ریال)',
            'حسن انجام کار (ریال)', 'بیمه (ریال)', 'ارزش افزوده (ریال)',
            'مبلغ فاکتور با احتساب ارزش افزوده (ریال)', 'مبلغ دریافتنی (ریال)',
            'جزئیات سامانه مودیان', 'وضعیت ارسال نسخه فیزیکی', 'شماره نامه',
            'پروژه', 'ایجاد توسط', 'وضعیت پرداخت', 'وضعیت تایید مدیر مالی', 'تاریخ ایجاد', 'تاریخ ویرایش'
        ]
        for col, title in enumerate(headers):
            worksheet.write(0, col, title, header_format)
        for row_num, inv in enumerate(qs, start=1):
            try:
                invoice_date_str = inv.get_invoice_date() or ''
            except Exception:
                invoice_date_str = ''
            created_at_str = inv.created_at.strftime('%Y-%m-%d %H:%M') if inv.created_at else ''
            updated_at_str = inv.updated_at.strftime('%Y-%m-%d %H:%M') if inv.updated_at else ''
            creator = (inv.created_by.get_full_name() or inv.created_by.username) if inv.created_by else ''
            row = [
                inv.id,
                str(inv.org) if inv.org else '',
                inv.proforma_invoice_number or '',
                inv.invoice_number or '',
                invoice_date_str,
                inv.fiscal_year or '',
                inv.get_official_type_display() if inv.official_type else 'رسمی',
                inv.invoice_title or '',
                inv.client_company or '',
                inv.amount or '',
                inv.tax_deducted or '',
                inv.performance_bond_insurance or '',
                inv.insurance or '',
                inv.vat or '',
                inv.invoice_amount_with_vat or '',
                inv.receivable_amount or '',
                (inv.taxpayer_system_details or '')[:500],
                inv.get_physical_copy_status_display() if inv.physical_copy_status else '',
                inv.letter_number or '',
                inv.project.title if inv.project else '',
                creator,
                inv.get_payment_status_display() if inv.payment_status else '',
                inv.get_finance_status_display() if getattr(inv, 'finance_status', None) else '',
                created_at_str,
                updated_at_str,
            ]
            for col, val in enumerate(row):
                if val is not None and val != '':
                    worksheet.write(row_num, col, val)
        workbook.close()
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        today = basejdatetime.datetime.now().strftime('%Y-%m-%d__%H-%M')
        response['Content-Disposition'] = f'attachment; filename="pre_invoices_{today}.xlsx"'
        response.write(output.getvalue())
        return response
