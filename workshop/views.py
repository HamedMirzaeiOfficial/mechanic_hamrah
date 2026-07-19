from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import generic
from tools.catalog import get_featured_tools
from .forms import (
    WorkshopSettingsForm,
    CustomerForm,
    InvoiceForm,
    InvoiceItemFormSet,
    VehicleForm,
    VehicleServicePlanFormSet,
    WorkshopExpenseForm,
    WorkshopSmsCampaignForm,
    WorkshopSmsSubscriptionRequestForm,
    WorkshopCustomerSegmentForm,
    ServiceReminderForm,
)
from .mixins import WorkshopOwnerRequiredMixin
from .models import (
    WorkshopCustomer, Vehicle, Invoice, ServiceReminder, VehicleServicePlan,
    WorkshopExpense, WorkshopCustomerSegment, WorkshopAppointment,
)
from .services import (
    get_user_workshop,
    ensure_workshop_for_owner,
    workshop_dashboard_stats,
    save_invoice_with_items,
    get_listing_status,
    upgrade_to_featured,
    save_workshop_vehicle,
    update_appointment_status,
    get_onboarding_checklist,
    get_invoice_share_url,
    get_workshop_public_url,
)
from .accounting_services import get_accounting_report, PERIOD_MONTH
from main.jalali_utils import format_jalali_date, parse_filter_date


class _WorkshopMixin(WorkshopOwnerRequiredMixin):
    def get_workshop(self):
        return get_user_workshop(self.request.user) or ensure_workshop_for_owner(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        workshop = self.get_workshop()
        context['workshop'] = workshop
        context['business_name'] = workshop.name if workshop else (self.request.user.first_name or 'کارگاه من')
        if workshop:
            context['listing_status'] = get_listing_status(workshop)
        return context


class DashboardView(_WorkshopMixin, generic.TemplateView):
    template_name = 'workshop/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'داشبورد'
        context['active_nav'] = 'dashboard'
        workshop = context['workshop']
        if workshop:
            context['stats'] = workshop_dashboard_stats(workshop)
            context['recent_invoices'] = workshop.invoices.select_related('customer', 'vehicle')[:5]
            context['recent_reminders'] = workshop.reminders.filter(is_completed=False).select_related(
                'customer', 'vehicle',
            )[:5]
            context['pending_appointments'] = workshop.appointments.filter(
                status=WorkshopAppointment.STATUS_PENDING,
            ).select_related('customer', 'customer_vehicle')[:5]
            context['onboarding'] = get_onboarding_checklist(workshop)
            context['public_url'] = get_workshop_public_url(workshop, request=self.request)
        context['featured_tools'] = get_featured_tools('workshop')
        return context


class CustomersView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/customers.html'
    context_object_name = 'customers'

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return WorkshopCustomer.objects.none()
        qs = workshop.customers.prefetch_related('vehicles')
        query = (self.request.GET.get('q') or '').strip()
        status = (self.request.GET.get('status') or '').strip()
        if query:
            qs = qs.filter(Q(full_name__icontains=query) | Q(phone__icontains=query))
        if status == 'active':
            qs = qs.filter(is_active=True)
        elif status == 'inactive':
            qs = qs.filter(is_active=False)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'مشتریان'
        context['active_nav'] = 'customers'
        workshop = self.get_workshop()
        all_customers = workshop.customers.all() if workshop else WorkshopCustomer.objects.none()
        context['customers_count'] = all_customers.count()
        context['customers_active_count'] = all_customers.filter(is_active=True).count()
        context['filter_q'] = (self.request.GET.get('q') or '').strip()
        context['filter_status'] = (self.request.GET.get('status') or '').strip()
        return context


class CustomerCreateView(_WorkshopMixin, generic.CreateView):
    template_name = 'workshop/customer_form.html'
    form_class = CustomerForm
    success_url = reverse_lazy('workshop:customers')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['workshop'] = self.get_workshop()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'مشتری جدید'
        context['active_nav'] = 'customers'
        return context

    def form_valid(self, form):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(self.request, 'ابتدا اطلاعات کارگاه را تکمیل کنید.')
            return redirect('workshop:settings')
        form.instance.workshop = workshop
        messages.success(self.request, 'مشتری با موفقیت ثبت شد.')
        return super().form_valid(form)


class VehiclesView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/vehicles.html'
    context_object_name = 'vehicles'

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return Vehicle.objects.none()
        return Vehicle.objects.filter(customer__workshop=workshop).select_related(
            'customer', 'customer_vehicle',
        ).prefetch_related('service_plans')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'خودروها'
        context['active_nav'] = 'vehicles'
        return context


class VehicleCreateView(_WorkshopMixin, generic.CreateView):
    template_name = 'workshop/vehicle_form.html'
    form_class = VehicleForm
    success_url = reverse_lazy('workshop:vehicles')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['workshop'] = self.get_workshop()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ثبت خودرو'
        context['active_nav'] = 'vehicles'
        return context

    def get_initial(self):
        initial = super().get_initial()
        customer_id = self.request.GET.get('customer') or self.kwargs.get('customer_id')
        if customer_id:
            initial['customer'] = customer_id
        return initial

    def get(self, request, *args, **kwargs):
        workshop = self.get_workshop()
        if workshop and not workshop.customers.filter(is_active=True).exists():
            messages.info(request, 'ابتدا یک مشتری ثبت کنید.')
            return redirect('workshop:customer-add')
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        vehicle = save_workshop_vehicle(self.get_workshop(), form)
        messages.success(self.request, 'خودرو ثبت شد. اکنون برنامه سرویس را تنظیم کنید.')
        return redirect('workshop:vehicle-services', pk=vehicle.pk)


class VehicleServicesView(_WorkshopMixin, generic.DetailView):
    template_name = 'workshop/vehicle_services.html'
    context_object_name = 'vehicle'
    pk_url_kwarg = 'pk'

    def get_queryset(self):
        workshop = self.get_workshop()
        return Vehicle.objects.filter(customer__workshop=workshop).select_related('customer', 'customer_vehicle')

    def get_context_data(self, **kwargs):
        from workshop.forms import SERVICE_PLAN_PRESETS
        from workshop.models import VehicleServicePlan

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'برنامه سرویس خودرو'
        context['active_nav'] = 'vehicles'
        plan_formset = kwargs.get('plan_formset')
        if plan_formset is None:
            if self.request.method == 'POST':
                plan_formset = VehicleServicePlanFormSet(self.request.POST, instance=self.object)
            else:
                plan_formset = VehicleServicePlanFormSet(instance=self.object)
        context['plan_formset'] = plan_formset
        context['service_presets'] = [
            {
                'type': preset['type'],
                'interval_km': preset['interval_km'],
                'interval_months': preset['interval_months'],
                'label': dict(VehicleServicePlan.SERVICE_CHOICES).get(preset['type'], preset['type']),
            }
            for preset in SERVICE_PLAN_PRESETS
        ]
        context['active_plans'] = self.object.service_plans.filter(is_active=True) if self.object else []
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        plan_formset = VehicleServicePlanFormSet(request.POST, instance=self.object)
        if plan_formset.is_valid():
            plan_formset.save()
            messages.success(request, 'برنامه سرویس ذخیره شد.')
            return redirect('workshop:vehicle-services', pk=self.object.pk)
        return self.render_to_response(self.get_context_data(plan_formset=plan_formset))


class InvoicesView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/invoices.html'
    context_object_name = 'invoices'

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return Invoice.objects.none()
        return workshop.invoices.select_related('customer', 'vehicle').prefetch_related('items')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'فاکتورها'
        context['active_nav'] = 'invoices'
        workshop = context['workshop']
        if workshop:
            context['stats'] = workshop_dashboard_stats(workshop)
        return context


class InvoiceDetailView(_WorkshopMixin, generic.DetailView):
    template_name = 'workshop/invoice_detail.html'
    context_object_name = 'invoice'
    pk_url_kwarg = 'pk'

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return Invoice.objects.none()
        return workshop.invoices.select_related('customer', 'vehicle').prefetch_related('items')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'جزئیات فاکتور'
        context['active_nav'] = 'invoices'
        invoice = context['invoice']
        context['share_url'] = get_invoice_share_url(invoice, request=self.request)
        context['show_reminder_cta'] = bool(invoice.vehicle_id)
        return context


class InvoicePdfView(_WorkshopMixin, generic.View):
    def get(self, request, pk):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:invoices')
        invoice = get_object_or_404(
            Invoice.objects.select_related('customer', 'vehicle', 'workshop').prefetch_related('items'),
            pk=pk,
            workshop=workshop,
        )
        from .invoice_pdf_services import build_invoice_pdf

        pdf_bytes = build_invoice_pdf(invoice)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="invoice-{invoice.invoice_number}.pdf"'
        return response


class InvoiceCreateView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/invoice_form.html'
    form_class = InvoiceForm
    success_url = reverse_lazy('workshop:invoices')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['workshop'] = self.get_workshop()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'فاکتور جدید'
        context['active_nav'] = 'invoices'
        if self.request.POST:
            context['item_formset'] = InvoiceItemFormSet(self.request.POST)
        else:
            context['item_formset'] = InvoiceItemFormSet()
        return context

    def get(self, request, *args, **kwargs):
        workshop = self.get_workshop()
        if workshop and not workshop.customers.filter(is_active=True).exists():
            messages.info(request, 'ابتدا یک مشتری ثبت کنید.')
            return redirect('workshop:customer-add')
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        workshop = self.get_workshop()
        form = self.get_form()
        item_formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and item_formset.is_valid():
            invoice = save_invoice_with_items(workshop, form, item_formset)
            messages.success(request, 'فاکتور با موفقیت ثبت شد.')
            return redirect('workshop:invoice-detail', pk=invoice.pk)
        return self.render_to_response(self.get_context_data(form=form, item_formset=item_formset))


class AppointmentsView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/appointments.html'
    context_object_name = 'appointments'
    paginate_by = 20

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return WorkshopAppointment.objects.none()
        qs = workshop.appointments.select_related('customer', 'customer_vehicle').order_by('-created_at')
        status = self.request.GET.get('status', '').strip()
        if status in dict(WorkshopAppointment.STATUS_CHOICES):
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'نوبت‌ها'
        context['active_nav'] = 'appointments'
        context['selected_status'] = self.request.GET.get('status', '').strip()
        workshop = context['workshop']
        if workshop:
            counts = workshop.appointments.values('status').annotate(total=Count('id'))
            context['status_counts'] = {row['status']: row['total'] for row in counts}
        return context


class AppointmentStatusUpdateView(_WorkshopMixin, generic.View):
    def post(self, request, pk):
        workshop = self.get_workshop()
        status = request.POST.get('status', '').strip()
        notes = request.POST.get('workshop_notes', '')
        appointment, error = update_appointment_status(workshop, pk, status, notes)
        if error:
            messages.error(request, error)
        else:
            label = appointment.get_status_display() if appointment else ''
            messages.success(request, f'وضعیت نوبت به «{label}» تغییر کرد.')
        next_url = request.POST.get('next') or reverse_lazy('workshop:appointments')
        return redirect(next_url)


class RemindersView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/reminders.html'
    context_object_name = 'reminders'

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return ServiceReminder.objects.none()
        qs = workshop.reminders.select_related('customer', 'vehicle')
        status = self.request.GET.get('status', 'active')
        if status == 'completed':
            qs = qs.filter(is_completed=True)
        elif status == 'all':
            pass
        else:
            qs = qs.filter(is_completed=False)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'یادآورها'
        context['active_nav'] = 'reminders'
        context['status_filter'] = self.request.GET.get('status', 'active')
        return context


class ReminderCreateView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/reminder_form.html'
    form_class = ServiceReminderForm
    success_url = reverse_lazy('workshop:reminders')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['workshop'] = self.get_workshop()
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        vehicle_id = self.request.GET.get('vehicle')
        customer_id = self.request.GET.get('customer')
        if vehicle_id:
            initial['vehicle'] = vehicle_id
        if customer_id:
            initial['customer'] = customer_id
        title = self.request.GET.get('title')
        if title:
            initial['title'] = title
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'افزودن یادآور'
        context['active_nav'] = 'reminders'
        return context

    def form_valid(self, form):
        if not self.get_workshop():
            messages.error(self.request, 'کارگاه یافت نشد.')
            return redirect('workshop:reminders')
        form.save()
        messages.success(self.request, 'یادآور ثبت شد.')
        return super().form_valid(form)


class ReminderCompleteView(_WorkshopMixin, generic.View):
    def post(self, request, pk):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:reminders')
        reminder = get_object_or_404(ServiceReminder, pk=pk, workshop=workshop)
        reminder.is_completed = True
        reminder.save(update_fields=['is_completed'])
        messages.success(request, 'یادآور به‌عنوان انجام‌شده علامت خورد.')
        next_url = request.POST.get('next') or reverse_lazy('workshop:reminders')
        return redirect(next_url)


class SmsView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/sms.html'
    form_class = WorkshopSmsCampaignForm
    success_url = reverse_lazy('workshop:sms')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        workshop = self.get_workshop()
        kwargs['workshop'] = workshop
        return kwargs

    def get_context_data(self, **kwargs):
        from workshop.sms_services import (
            get_sms_quota_status,
            get_sms_templates_for_ui,
            get_customer_app_url,
            serialize_subscription,
            has_active_sms_subscription,
            get_sms_platform_health,
        )
        from payments.services import get_payment_ops_health

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'پیامک'
        context['active_nav'] = 'sms'
        context['sms_health'] = get_sms_platform_health()
        context['payment_health'] = get_payment_ops_health()
        workshop = context['workshop']
        if workshop:
            context['sms_quota'] = get_sms_quota_status(workshop)
            context['sms_templates'] = get_sms_templates_for_ui()
            context['customer_app_url'] = get_customer_app_url(workshop, request=self.request)
            context['recent_sms_logs'] = workshop.sms_logs.all()[:10]
            context['active_customers_count'] = workshop.customers.filter(is_active=True).count()
            context['customer_segments'] = workshop.customer_segments.all()
            context['subscription'] = serialize_subscription(getattr(workshop, 'sms_subscription', None))
            context['has_subscription'] = has_active_sms_subscription(workshop)
        return context

    def form_valid(self, form):
        from workshop.sms_services import send_sms_campaign

        workshop = self.get_workshop()
        if not workshop:
            messages.error(self.request, 'کارگاه یافت نشد.')
            return redirect('workshop:sms')

        if form.cleaned_data.get('send_to_all'):
            customers = list(workshop.customers.filter(is_active=True))
        elif form.cleaned_data.get('send_to_segment'):
            segment = form.cleaned_data['segment']
            customers = list(segment.customers.filter(is_active=True).distinct())
        else:
            customers = list(form.cleaned_data['customers'])

        result = send_sms_campaign(
            workshop,
            customers,
            form.cleaned_data['template'],
            custom_message=form.cleaned_data.get('custom_message', ''),
            request=self.request,
        )

        if result['sent']:
            quota_msg = ''
            if not result['quota'].get('uses_own_panel'):
                quota_msg = f' سهمیه باقی‌مانده: {result["quota"]["remaining"]}.'
            messages.success(self.request, f'{result["sent"]} پیامک با موفقیت ارسال شد.{quota_msg}')
        elif result['errors']:
            messages.error(self.request, result['errors'][0])
        else:
            messages.warning(self.request, 'پیامکی ارسال نشد.')

        return redirect('workshop:sms')


class SmsSubscriptionView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/sms_subscription.html'
    form_class = WorkshopSmsSubscriptionRequestForm
    success_url = reverse_lazy('workshop:sms-panel')

    def get_context_data(self, **kwargs):
        from django.conf import settings
        from workshop.sms_services import (
            get_sms_plans, get_sms_quota_status, serialize_subscription, has_active_sms_subscription,
        )

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'اشتراک پیامک'
        context['active_nav'] = 'sms'
        workshop = context['workshop']
        context['sms_plans'] = get_sms_plans()
        context['support_phone'] = getattr(settings, 'WORKSHOP_SMS_SUPPORT_PHONE', '')
        if workshop:
            context['sms_quota'] = get_sms_quota_status(workshop)
            context['subscription'] = serialize_subscription(getattr(workshop, 'sms_subscription', None))
            context['has_subscription'] = has_active_sms_subscription(workshop)
        return context

    def form_valid(self, form):
        from payments.services import start_payment_for_sms_subscription
        from workshop.sms_services import request_sms_subscription

        workshop = self.get_workshop()
        if not workshop:
            messages.error(self.request, 'کارگاه یافت نشد.')
            return redirect('workshop:sms-panel')

        subscription, error = request_sms_subscription(workshop, form.cleaned_data['plan_id'])
        if error and not subscription:
            messages.warning(self.request, error)
            return redirect('workshop:sms-panel')
        if error and subscription and subscription.is_active():
            messages.info(self.request, error)
            return redirect('workshop:sms-panel')

        redirect_url, pay_error = start_payment_for_sms_subscription(self.request, subscription)
        if pay_error:
            messages.warning(
                self.request,
                f'درخواست ثبت شد اما شروع پرداخت ممکن نشد: {pay_error}',
            )
            return redirect('workshop:sms-panel')
        return redirect(redirect_url)


class SmsSegmentsView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/sms_segments.html'
    form_class = WorkshopCustomerSegmentForm
    success_url = reverse_lazy('workshop:sms-segments')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'دسته‌های پیامک'
        context['active_nav'] = 'sms'
        workshop = context['workshop']
        if workshop:
            context['segments'] = workshop.customer_segments.annotate(
                customer_count=Count('customers', filter=Q(customers__is_active=True)),
            )
        return context

    def form_valid(self, form):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(self.request, 'کارگاه یافت نشد.')
            return redirect('workshop:sms-segments')
        segment = form.save(commit=False)
        segment.workshop = workshop
        segment.save()
        messages.success(self.request, f'دسته «{segment.name}» ایجاد شد.')
        return redirect('workshop:sms-segments')


class SmsSegmentDeleteView(_WorkshopMixin, generic.View):
    def post(self, request, pk):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:sms-segments')
        WorkshopCustomerSegment.objects.filter(workshop=workshop, pk=pk).delete()
        messages.success(request, 'دسته حذف شد.')
        return redirect('workshop:sms-segments')


class SettingsView(_WorkshopMixin, generic.FormView):
    template_name = 'workshop/settings.html'
    form_class = WorkshopSettingsForm
    success_url = reverse_lazy('workshop:settings')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        workshop = self.get_workshop()
        if workshop:
            kwargs['instance'] = workshop
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'تنظیمات کارگاه'
        context['active_nav'] = 'settings'
        workshop = context['workshop']
        if workshop:
            context['settings_workshop'] = workshop
            context['public_url'] = get_workshop_public_url(workshop, request=self.request)
        from payments.services import get_payment_ops_health
        from workshop.sms_services import get_sms_platform_health
        context['payment_health'] = get_payment_ops_health()
        context['sms_health'] = get_sms_platform_health()
        return context

    def form_valid(self, form):
        workshop = self.get_workshop()
        if not workshop:
            workshop = ensure_workshop_for_owner(self.request.user)
            form.instance.pk = workshop.pk
        form.save()
        messages.success(self.request, 'اطلاعات کارگاه ذخیره شد.')
        return super().form_valid(form)


class FeaturedUpgradeView(_WorkshopMixin, generic.View):
    def post(self, request):
        from django.conf import settings
        from payments.services import start_payment_for_featured

        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:settings')

        status = get_listing_status(workshop)
        if not status['eligible_for_featured']:
            messages.error(request, 'برای لیست ویژه حداقل ۳ نظر و امتیاز ۴ از ۵ لازم است.')
            return redirect('workshop:settings')
        if status['is_featured']:
            messages.info(request, 'لیست ویژه شما هم‌اکنون فعال است.')
            return redirect('workshop:settings')

        amount = int(getattr(settings, 'FEATURED_LISTING_PRICE', 299000))
        redirect_url, error = start_payment_for_featured(request, workshop, amount)
        if error:
            messages.error(request, error)
            return redirect('workshop:settings')
        return redirect(redirect_url)


class AccountingDashboardView(_WorkshopMixin, generic.TemplateView):
    template_name = 'workshop/accounting_dashboard.html'

    def get_context_data(self, **kwargs):
        from workshop.accounting_services import PERIOD_LABELS

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'حسابداری'
        context['active_nav'] = 'accounting'
        workshop = context['workshop']
        period = self.request.GET.get('period', PERIOD_MONTH)
        date_from_raw = self.request.GET.get('from', '')
        date_to_raw = self.request.GET.get('to', '')
        context['selected_period'] = period
        context['period_choices'] = [
            ('today', PERIOD_LABELS['today']),
            ('week', PERIOD_LABELS['week']),
            ('month', PERIOD_LABELS['month']),
            ('year', PERIOD_LABELS['year']),
            ('custom', PERIOD_LABELS['custom']),
        ]
        context['date_from'] = format_jalali_date(parse_filter_date(date_from_raw)) if date_from_raw else ''
        context['date_to'] = format_jalali_date(parse_filter_date(date_to_raw)) if date_to_raw else ''
        if workshop:
            context['report'] = get_accounting_report(workshop, period, date_from_raw, date_to_raw)
            context['today_report'] = get_accounting_report(workshop, 'today')
        return context


class ReportsView(_WorkshopMixin, generic.TemplateView):
    template_name = 'workshop/reports.html'

    def get_context_data(self, **kwargs):
        from workshop.accounting_services import PERIOD_LABELS

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'گزارشات'
        context['active_nav'] = 'reports'
        workshop = context['workshop']
        period = self.request.GET.get('period', PERIOD_MONTH)
        date_from_raw = self.request.GET.get('from', '')
        date_to_raw = self.request.GET.get('to', '')
        context['selected_period'] = period
        context['period_choices'] = [
            ('today', PERIOD_LABELS['today']),
            ('week', PERIOD_LABELS['week']),
            ('month', PERIOD_LABELS['month']),
            ('year', PERIOD_LABELS['year']),
            ('custom', PERIOD_LABELS['custom']),
        ]
        context['date_from'] = format_jalali_date(parse_filter_date(date_from_raw)) if date_from_raw else ''
        context['date_to'] = format_jalali_date(parse_filter_date(date_to_raw)) if date_to_raw else ''
        if workshop:
            context['report'] = get_accounting_report(workshop, period, date_from_raw, date_to_raw)
        return context


class ExpensesView(_WorkshopMixin, generic.ListView):
    template_name = 'workshop/expenses.html'
    context_object_name = 'expenses'
    paginate_by = 25

    def get_queryset(self):
        workshop = self.get_workshop()
        if not workshop:
            return WorkshopExpense.objects.none()
        qs = workshop.expenses.all()
        category = self.request.GET.get('category', '').strip()
        payment = self.request.GET.get('payment', '').strip()
        if category:
            qs = qs.filter(category=category)
        if payment:
            qs = qs.filter(payment_method=payment)
        return qs

    def get_context_data(self, **kwargs):
        from workshop.models import WorkshopExpense

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'هزینه‌ها'
        context['active_nav'] = 'expenses'
        context['category_choices'] = WorkshopExpense.CATEGORY_CHOICES
        context['payment_choices'] = WorkshopExpense.PAYMENT_CHOICES
        context['filter_category'] = self.request.GET.get('category', '')
        context['filter_payment'] = self.request.GET.get('payment', '')
        workshop = context['workshop']
        if workshop:
            context['report'] = get_accounting_report(workshop, PERIOD_MONTH)
        return context


class ExpenseCreateView(_WorkshopMixin, generic.CreateView):
    template_name = 'workshop/expense_form.html'
    form_class = WorkshopExpenseForm
    success_url = reverse_lazy('workshop:expenses')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ثبت هزینه'
        context['active_nav'] = 'expenses'
        return context

    def form_valid(self, form):
        form.instance.workshop = self.get_workshop()
        messages.success(self.request, 'هزینه با موفقیت ثبت شد.')
        return super().form_valid(form)
