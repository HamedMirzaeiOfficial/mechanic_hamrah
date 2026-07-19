from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import generic

from .forms import CustomerForm, WorkshopSettingsForm
from .mixins import WorkshopOwnerRequiredMixin
from .models import Invoice, Workshop
from .services import (
    ensure_workshop_for_owner,
    ensure_workshop_public_slug,
    get_onboarding_checklist,
    get_user_workshop,
    get_workshop_public_url,
    seed_workshop_sample_data,
    make_qr_data_uri,
    dismiss_onboarding,
    log_funnel_event,
    create_guest_appointment,
)
from workshop.sms_services import get_customer_app_url, send_workshop_sms


class _GrowthWorkshopMixin(WorkshopOwnerRequiredMixin):
    def get_workshop(self):
        return get_user_workshop(self.request.user) or ensure_workshop_for_owner(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        workshop = self.get_workshop()
        context['workshop'] = workshop
        context['business_name'] = workshop.name if workshop else (self.request.user.first_name or 'کارگاه من')
        return context


class OnboardingWizardView(_GrowthWorkshopMixin, generic.TemplateView):
    template_name = 'workshop/onboarding.html'

    def get(self, request, *args, **kwargs):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:settings')
        checklist = get_onboarding_checklist(workshop)
        if checklist['is_complete'] and request.GET.get('force') != '1':
            return redirect('workshop:dashboard')
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        workshop = context['workshop']
        step = int(self.request.GET.get('step') or self.request.session.get('mh_onboard_step') or 1)
        step = max(1, min(3, step))
        self.request.session['mh_onboard_step'] = step
        context['page_title'] = 'شروع سریع کارگاه'
        context['active_nav'] = 'dashboard'
        context['step'] = step
        context['checklist'] = get_onboarding_checklist(workshop)
        context['settings_form'] = WorkshopSettingsForm(instance=workshop)
        context['customer_form'] = CustomerForm(workshop)
        context['invite_url'] = get_customer_app_url(workshop, request=self.request)
        context['public_url'] = get_workshop_public_url(workshop, request=self.request)
        context['qr_url'] = make_qr_data_uri(context['invite_url'])
        return context

    def post(self, request, *args, **kwargs):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:settings')

        action = request.POST.get('action', 'profile')
        if action == 'profile':
            form = WorkshopSettingsForm(request.POST, instance=workshop)
            if form.is_valid():
                form.save()
                ensure_workshop_public_slug(workshop)
                request.session['mh_onboard_step'] = 2
                messages.success(request, 'اطلاعات کارگاه ذخیره شد.')
                return redirect(f"{reverse('workshop:onboarding')}?step=2")
            messages.error(request, 'لطفاً خطاهای فرم را برطرف کنید.')
            return redirect(f"{reverse('workshop:onboarding')}?step=1")

        if action == 'customer':
            form = CustomerForm(workshop, request.POST)
            if form.is_valid():
                customer = form.save(commit=False)
                customer.workshop = workshop
                customer.save()
                form.save_m2m()
                request.session['mh_onboard_step'] = 3
                messages.success(request, 'اولین مشتری ثبت شد.')
                return redirect(f"{reverse('workshop:onboarding')}?step=3")
            messages.error(request, 'لطفاً نام و موبایل مشتری را درست وارد کنید.')
            return redirect(f"{reverse('workshop:onboarding')}?step=2")

        if action == 'invite_copied':
            workshop.onboarding_invite_sent = True
            workshop.save(update_fields=['onboarding_invite_sent'])
            get_onboarding_checklist(workshop)
            messages.success(request, 'لینک دعوت کپی شد. می‌توانید از داشبورد ادامه دهید.')
            return redirect('workshop:dashboard')

        if action == 'dismiss':
            dismiss_onboarding(workshop)
            messages.info(request, 'راه‌اندازی را بعداً از داشبورد ادامه دهید.')
            return redirect('workshop:dashboard')

        if action == 'skip':
            messages.info(request, 'می‌توانید بعداً از داشبورد مراحل را کامل کنید.')
            return redirect('workshop:dashboard')

        return redirect('workshop:onboarding')


class OnboardingSampleDataView(_GrowthWorkshopMixin, generic.View):
    def post(self, request):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:dashboard')
        seed_workshop_sample_data(workshop)
        messages.success(request, 'داده نمونه (مشتری، خودرو و فاکتور) ساخته شد.')
        next_url = request.POST.get('next') or reverse('workshop:dashboard')
        return redirect(next_url)


class InviteCustomersView(_GrowthWorkshopMixin, generic.TemplateView):
    template_name = 'workshop/invite_customers.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        workshop = context['workshop']
        ensure_workshop_public_slug(workshop)
        invite_url = get_customer_app_url(workshop, request=self.request)
        public_url = get_workshop_public_url(workshop, request=self.request)
        context['page_title'] = 'دعوت مشتری'
        context['active_nav'] = 'invite'
        context['invite_url'] = invite_url
        context['public_url'] = public_url
        context['qr_url'] = make_qr_data_uri(invite_url)
        log_funnel_event('invite_open', workshop=workshop, user=self.request.user)
        return context

    def post(self, request):
        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:invite')

        if request.POST.get('action') == 'invite_copied':
            workshop.onboarding_invite_sent = True
            workshop.save(update_fields=['onboarding_invite_sent'])
            get_onboarding_checklist(workshop)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                from django.http import JsonResponse
                return JsonResponse({'ok': True})
            messages.success(request, 'لینک دعوت کپی شد.')
            return redirect('workshop:invite')

        phone = (request.POST.get('phone') or '').strip()
        if len(phone) != 11 or not phone.startswith('09'):
            messages.error(request, 'شماره موبایل معتبر نیست.')
            return redirect('workshop:invite')

        invite_url = get_customer_app_url(workshop, request=request)
        message = (
            f'{workshop.name}\n'
            f'برای پیگیری سرویس خودرو و دریافت یادآور، وارد اپ مکانیک همراه شوید:\n'
            f'{invite_url}'
        )
        result = send_workshop_sms(workshop, phone, message, subject='mh_invite')
        ok = result[0] if isinstance(result, (tuple, list)) else bool(result)
        workshop.onboarding_invite_sent = True
        workshop.save(update_fields=['onboarding_invite_sent'])
        get_onboarding_checklist(workshop)
        if ok:
            messages.success(request, 'پیامک دعوت ارسال شد.')
        else:
            err = result[2] if isinstance(result, (tuple, list)) and len(result) > 2 else ''
            messages.warning(
                request,
                err or 'دعوت ثبت شد؛ ارسال پیامک ممکن است به‌خاطر سهمیه یا تنظیمات ناموفق باشد.',
            )
        return redirect('workshop:invite')


class PublicWorkshopProfileView(generic.DetailView):
    template_name = 'workshop/public_profile.html'
    context_object_name = 'workshop'
    slug_field = 'public_slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Workshop.objects.prefetch_related('categories').select_related('owner')

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        log_funnel_event('invite_open', workshop=self.object, user=request.user, metadata={'source': 'public'})
        return response

    def get_context_data(self, **kwargs):
        from django.urls import reverse
        from workshop.services import get_listing_status, get_workshop_public_url
        from workshop.models import WorkshopAppointment, WorkshopReview
        from workshop.sms_services import get_customer_app_url

        context = super().get_context_data(**kwargs)
        workshop = self.object
        public_path = reverse('workshop_public', kwargs={'slug': workshop.public_slug})
        context['page_title'] = workshop.name
        context['listing_status'] = get_listing_status(workshop)
        context['categories'] = workshop.categories.filter(is_active=True)
        context['can_book'] = (
            self.request.user.is_authenticated
            and getattr(self.request.user, 'is_verified_customer', False)
        )
        context['service_types'] = WorkshopAppointment.SERVICE_CHOICES
        context['recent_reviews'] = WorkshopReview.objects.filter(
            workshop=workshop,
        ).select_related('customer').order_by('-created_at')[:5]
        context['og_title'] = f'{workshop.name} | مکانیک همراه'
        context['og_description'] = (
            (f'{workshop.city} — ' if workshop.city else '')
            + (workshop.address or f'رزرو نوبت و مشاهده خدمات {workshop.name} در مکانیک همراه')
        )
        context['og_image'] = self.request.build_absolute_uri(
            '/static/intro/img/logo/mh-app-icon.png'
        )
        context['public_url'] = get_workshop_public_url(workshop, request=self.request)
        context['register_url'] = get_customer_app_url(
            workshop, request=self.request, next_path=public_path,
        )
        context['login_url'] = (
            f"{reverse('mh_auth:customer-login')}?next={public_path}&ref=w{workshop.pk}"
        )
        context['appointments_url'] = reverse('tools:my-appointments')
        context['book_url'] = reverse('workshop_public_book', kwargs={'slug': workshop.public_slug})
        context['vehicles_url'] = reverse('accounts:my-vehicles')
        return context

    # Guest/logged-in booking uses workshop_public_book JSON endpoint from the template.


class PublicInvoiceShareView(generic.DetailView):
    template_name = 'workshop/invoice_share.html'
    context_object_name = 'invoice'
    slug_field = 'share_token'
    slug_url_kwarg = 'token'

    def get_queryset(self):
        return Invoice.objects.select_related(
            'workshop', 'customer', 'vehicle',
        ).prefetch_related('items')

    def get_object(self, queryset=None):
        qs = queryset or self.get_queryset()
        return get_object_or_404(qs, share_token=self.kwargs['token'])

    def get_context_data(self, **kwargs):
        from django.urls import reverse
        from workshop.sms_services import get_customer_app_url
        from workshop.services import get_workshop_public_url, ensure_workshop_public_slug

        context = super().get_context_data(**kwargs)
        invoice = self.object
        workshop = invoice.workshop
        ensure_workshop_public_slug(workshop)
        context['page_title'] = f'فاکتور {invoice.invoice_number}'
        context['og_title'] = f'فاکتور {invoice.invoice_number} — {workshop.name}'
        context['og_description'] = f'مبلغ {invoice.total_amount:,} تومان'
        context['register_url'] = get_customer_app_url(workshop, request=self.request)
        context['public_url'] = get_workshop_public_url(workshop, request=self.request)
        context['review_cta_url'] = f"{reverse('tools:find-workshop')}?q={workshop.name}"
        return context


class PublicWorkshopBookView(generic.View):
    """JSON book endpoint for public profile (guest or logged-in customer)."""

    def post(self, request, slug):
        import json
        from django.http import JsonResponse
        from workshop.services import create_customer_appointment, create_guest_appointment

        workshop = get_object_or_404(Workshop, public_slug=slug)
        try:
            body = json.loads(request.body.decode() or '{}')
        except json.JSONDecodeError:
            body = request.POST.dict()

        user = request.user
        if user.is_authenticated and getattr(user, 'is_verified_customer', False):
            appointment, error = create_customer_appointment(user, workshop, body)
        else:
            appointment, error = create_guest_appointment(workshop, body)

        if error:
            return JsonResponse({'error': error}, status=400)

        message = 'درخواست نوبت ثبت شد.'
        if not (user.is_authenticated and getattr(user, 'is_verified_customer', False)):
            message += ' برای پیگیری سوابق با همین موبایل در اپ ثبت‌نام کنید.'

        return JsonResponse({
            'success': True,
            'message': message,
            'appointment_id': appointment.pk,
            'is_guest': not bool(appointment.customer_id),
        }, status=201)


class StarterPackView(_GrowthWorkshopMixin, generic.View):
    """Pay once for SMS starter plan + 30-day featured listing."""

    def post(self, request):
        from django.conf import settings
        from payments.services import create_payment, request_gateway_redirect
        from payments.models import Payment
        from workshop.sms_services import request_sms_subscription

        workshop = self.get_workshop()
        if not workshop:
            messages.error(request, 'کارگاه یافت نشد.')
            return redirect('workshop:settings')

        plan_id = getattr(settings, 'STARTER_PACK_SMS_PLAN', 'starter')
        subscription, error = request_sms_subscription(workshop, plan_id)
        if error and not subscription:
            messages.warning(request, error)
            return redirect('intro:pricing')

        amount = int(getattr(settings, 'STARTER_PACK_PRICE', 399000))
        payment = create_payment(
            user=request.user,
            purpose=Payment.PURPOSE_STARTER,
            object_id=workshop.pk,
            amount=amount,
            description='پکیج شروع کارگاه — پیامک + لیست ویژه ۳۰ روز',
            metadata={
                'workshop_id': workshop.pk,
                'subscription_id': subscription.pk if subscription else None,
                'plan_id': plan_id,
                'include_featured': True,
            },
        )
        redirect_url, pay_error = request_gateway_redirect(request, payment)
        if pay_error:
            messages.error(request, pay_error)
            return redirect('intro:pricing')
        return redirect(redirect_url)
