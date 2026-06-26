from re import template
from django.http import HttpResponse, HttpResponseRedirect, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.views import LoginView as BaseLoginView
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views import generic
from django.contrib.auth.views import PasswordChangeView
from .models import *
from .mixins import *
from main.models import *
from django.db.models import *
from django.contrib import messages
from django import forms
import requests
from config.settings import KAVENEGAR_API_KEY
from .forms import *
from django.core.mail import EmailMessage
from django.template.loader import get_template
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from main.utils import *
from django.contrib.auth import authenticate, login
from django.core.cache import cache
from django.utils import timezone
import os


# ------------------------------ Login View ------------------------------
class LoginView(BaseLoginView):
    template_name = 'accounts/login.html'
    success_url = '/'

    def get_success_url(self):
        if 'next' in self.request.session:
            return self.request.session['next']
        return self.success_url

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect('/dashboard/')

        if 'next' in request.GET:
            request.session['next'] = request.GET['next']

        if os.getenv('PRODUCTION') == 'True' or 1:
            return redirect('accounts:sms-login')
        return self.render_to_response(self.get_context_data())


def sms_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = False
    context["login_with_sms"] = True
    context["login_with_username_password"] = False
    
    if request.method == 'POST':
        phone = request.POST.get('phone', None)

        if phone:
            the_user = User.objects.filter(Q(phone=phone))
            if the_user.exists():
                the_user = the_user.first()

                try:
                    new_vertify_code = VerifyCode.objects.create(user=the_user, subject="login")
                except Exception as e:
                    context['error'] =  "خطا در ایجاد رمز ورود!"
                    return render(request, template_name, context)

                
                data = {
                    "receptor": the_user.phone,
                    "token": new_vertify_code.code,
                    "template": 'sdo-login'
                }            
                
                if send_sms(data, 'phone_verify', the_user):
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)
                else:
                    context['error'] =  "خطا در ارسال پیامک رمز ورود!"
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)
            else:
                context['error'] =  "کاربر یافت نشد!"
        else:
            context['error'] =  "کاربر یافت نشد!"
    return render(request, template_name, context)


def email_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = True
    context["login_with_sms"] = False
    context["login_with_username_password"] = False
    
    if request.method == 'POST':
        email = request.POST.get('email', None)

        if email:
            the_user = User.objects.filter(Q(email=email))
            if the_user.exists():
                the_user = the_user.first()

                try:
                    new_vertify_code = VerifyCode.objects.create(user=the_user, subject="login")
                except Exception as e:
                    context['error'] =  "خطا در ایجاد رمز ورود!"
                    return render(request, template_name, context)
                else:
                     data = {
                "user": the_user,
                "code": new_vertify_code.code,
                "domain": 'sdo.ir'
                }
                email_message = get_template('accounts/email_login_txt.html').render(data)
                try:
                    msg = EmailMessage(
                        f"ورود به اس دو",
                        email_message,
                        'Sdo <info@sdo.ir>',
                        [the_user.email]
                    )
                    msg.content_subtype = "html"
                    msg.send()
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)

                except Exception as e:
                    context['error'] = e

            else:
                context['error'] =  "کاربر یافت نشد!"
        else:
            context['error'] =  "کاربر یافت نشد!"
    return render(request, template_name, context)


def username_password_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = False
    context["login_with_sms"] = False
    context["login_with_username_password"] = True

    if request.method == 'POST':
        username = request.POST.get('username', None)
        password = request.POST.get('password', None)

        if username and password:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                if 'next' in request.session:
                    return redirect(request.session['next'])
                return redirect("main:dashboard")
            
            else:
                context['error'] = "نام کاربری یا رمز عبور اشتباه است!"
        else:
            context['error'] = "لطفاً نام کاربری و رمز عبور را وارد کنید!"

    return render(request, template_name, context)


def sms_login_verification_view(request, phone):
    template_name = 'accounts/sms_login_confirm.html'
    context = {}

    if request.method == 'POST':
        the_user = User.objects.get(Q(phone=phone))
        verify_code = request.POST.get('verify_code', None)
        if verify_code:
            verify = VerifyCode.objects.filter(user=the_user, subject='login', status=1)
            if verify.exists():
                verify = verify.last()
                if verify.code == verify_code:
                    verify.attempts += 1
                    verify.status = 2
                    verify.save()
                    login(request, the_user)
                    if 'next' in request.session:
                        return redirect(request.session['next'])
                    return redirect("main:dashboard")
                else:
                    verify.attempts += 1
                    if verify.attempts >= 5:
                        verify.status = 0
                    verify.save()
                    context['error'] =  "رمز ورود نامعتبر است!"
                    return render(request, template_name, context)
            else:
                context['error'] =  "رمز ورود منقضی شده است!"
                return render(request, template_name, context)
    return render(request, template_name, context)


# ------------------------------ User SignUp View ------------------------------
class SignUpView(SuccessMessageMixin, generic.CreateView):
  template_name = 'accounts/signup.html'
  success_url = reverse_lazy('accounts:login')
  form_class = UserSignUpForm
  success_message = "ثبت نام شما با موفقیت انجام شد."


# ------------------------------ Password Change View ------------------------------
class PasswordChangeView(LoginRequiredMixin, SuccessMessageMixin, PasswordChangeView):
    template_name = 'accounts/password_change.html'
    model = User
    success_url = reverse_lazy('accounts:password-change')
    success_message = 'کلمه‌عبور جدید با موفقیت ثبت شد.'

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        form.fields["old_password"].label = 'کلمه عبور فعلی'
        form.fields["new_password1"].label = 'کلمه عبور جدید'
        form.fields["new_password2"].label = 'تایید کلمه عبور جدید'
        for name in ('old_password', 'new_password1', 'new_password2'):
            placeholders = {
                'old_password': 'رمز فعلی خود را وارد کنید',
                'new_password1': 'رمز جدید (حداقل ۸ کاراکتر)',
                'new_password2': 'تکرار رمز جدید',
            }
            form.fields[name].widget.attrs.update({
                'class': 'mh-form-control',
                'dir': 'ltr',
                'autocomplete': 'off',
                'placeholder': placeholders[name],
            })
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['page_title'] = 'تغییر کلمه عبور'
        context['active_nav'] = 'profile'
        context['is_workshop_owner'] = user.is_verified_workshop_owner
        context['is_customer'] = user.is_verified_customer
        return context


# ------------------------------ Users View ------------------------------
class UsersView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    model = User
    template_name = 'accounts/users.html'
    context_object_name = 'user_list'
    
    def get_queryset(self):
        if self.request.user.is_superuser:
            return User.objects.filter(org=self.request.user.org).order_by('-is_main_manager', '-is_manager', '-date_joined')
        return User.objects.exclude(is_superuser=True)

@login_required
def switch_user_view(request):
    if request.user.username.lower() != 'hamed':
        return HttpResponseForbidden("دسترسی ندارید.")

    users_qs = User.objects.filter(is_active=True)
    users_qs = users_qs.order_by('first_name', 'last_name', 'username')

    if request.method != 'POST':
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    target_user_id = request.POST.get('target_user', None)
    if not target_user_id:
        messages.error(request, "کاربر مقصد انتخاب نشده است.")
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    target_user = users_qs.filter(pk=target_user_id).first()
    if not target_user:
        messages.error(request, "کاربر انتخاب شده معتبر نیست.")
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    login(request, target_user, backend='django.contrib.auth.backends.ModelBackend')
    messages.success(request, f"با حساب {target_user.username} وارد شدید.")

    next_url = request.POST.get('next_url', None) or '/dashboard/'
    return redirect(next_url)


@login_required
def update_user_priority_cost(request, user_id):
    """Update user priority_cost via AJAX"""
    if not request.user.is_main_manager and not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'دسترسی ندارید'}, status=403)
    
    if request.method == 'POST':
        try:
            user = get_object_or_404(User, id=user_id)
            priority_cost = request.POST.get('priority_cost', None)
            
            if priority_cost is None:
                return JsonResponse({'success': False, 'message': 'مقدار هزینه ارسال نشده'}, status=400)
            
            try:
                priority_cost = int(priority_cost)
                if priority_cost < 0:
                    return JsonResponse({'success': False, 'message': 'مقدار هزینه نمی‌تواند منفی باشد'}, status=400)
            except ValueError:
                return JsonResponse({'success': False, 'message': 'مقدار هزینه نامعتبر است'}, status=400)
            
            user.priority_cost = priority_cost
            user.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'هزینه ساعت کاری {user.get_full_name()} با موفقیت به‌روزرسانی شد',
                'priority_cost': user.priority_cost
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'message': 'فقط POST مجاز است'}, status=405)


class AddUserView(LoginRequiredMixin,AdminAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'accounts/add_user.html'
    model = User
    fields = ['username', 'password', 'first_name', 'last_name', 'phone', 'email', 'is_active', 'is_manager', 'org']
    submit_input = ""

    def _get_locked_org(self):
        """For this page, always lock created user's org to request.user.org."""
        return getattr(self.request.user, 'org', None)

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        for field in form.fields.values():
            field.widget.attrs['title'] = ""
            field.widget.attrs.update({'autocomplete': 'off'})

        user_org = self._get_locked_org()
        if user_org:
            # Always lock org. No org selection dropdown on UI.
            form.fields['org'].initial = user_org
            form.fields['org'].queryset = Organization.objects.filter(pk=user_org.pk)
            form.fields['org'].disabled = True

        return form

    def get_success_message(self, *args, **kwargs):
        return f"{self.object.username} با موفقیت ثبت گردید."

    def get_success_url(self):
        if self.submit_input == 'ثبت':
            return reverse_lazy('accounts:users')
        elif self.submit_input == 'ثبت و ایجاد یکی دیگر':
            return reverse_lazy('accounts:add-user')

    def form_valid(self, form):
        print(self.request.POST.get('submit', None))
        self.submit_input = self.request.POST.get('submit', 'ثبت')
        form.instance.created_by = self.request.user
        form.instance.set_password(form.cleaned_data['password'])

        user_org = self._get_locked_org()
        if not user_org:
            form.add_error('org', 'سازمان کاربر مشخص نیست.')
            return self.form_invalid(form)

        # Force org regardless of any tampered POST payload.
        form.instance.org = user_org

        return super(AddUserView, self).form_valid(form)


class EditUserView(LoginRequiredMixin, AdminAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'accounts/edit_user.html'
    model = User
    fields = ['username', 'first_name', 'last_name', 'phone', 'email', 'is_active', 'is_manager', 'org']
    submit_input = ""
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        for field in form.fields.values():
            field.widget.attrs['title'] = ""
        form.fields['phone'].widget = forms.NumberInput(attrs={'placeholder': '0912*******'})
        return form

    def get_success_message(self, *args, **kwargs):
        return f"{self.object.username} با موفقیت به‌روزرسانی گردید."

    def get_success_url(self):
        if self.submit_input == 'ثبت':
            return reverse_lazy('accounts:users')
        elif self.submit_input == 'ثبت و ادامه ویرایش':
            return reverse_lazy('accounts:edit-user', kwargs={"username": self.object.username})

    def form_valid(self, form):
        self.submit_input = self.request.POST['submit']
        return super(EditUserView, self).form_valid(form)


class DeleteUserView(LoginRequiredMixin, AdminAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = User
    success_url = reverse_lazy('accounts:users')
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(self.request, f"{obj.username} با موفقیت حذف گردید.")
        obj.delete()
        return HttpResponseRedirect(self.success_url)        


class ProfileView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = User
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('accounts:profile')
    success_message = 'پروفایل با موفقیت به‌روزرسانی شد.'
    form_class = ProfileForm

    def get_object(self):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['page_title'] = 'پروفایل من'
        context['active_nav'] = 'profile'
        context['is_workshop_owner'] = user.is_verified_workshop_owner
        context['is_customer'] = user.is_verified_customer

        context['national_id'] = user.national_id
        if not context['national_id']:
            profile = getattr(user, 'workshop_owner_profile', None) or getattr(user, 'customer_profile', None)
            if profile:
                context['national_id'] = profile.national_id

        if context['is_workshop_owner']:
            from workshop.services import get_user_workshop
            context['workshop'] = get_user_workshop(user)

        if context['is_customer']:
            from accounts.models import CustomerVehicle
            context['customer_vehicles'] = CustomerVehicle.objects.filter(owner=user)[:5]

        return context


# ------------------------------ User verifications ------------------------------

def _verification_page_context(request, page_title):
    from accounts.mh_app import is_mh_app_user, get_mh_app_home_url
    from django.urls import reverse

    user = request.user
    ctx = {
        'page_title': page_title,
        'active_nav': 'profile',
        'is_workshop_owner': getattr(user, 'is_verified_workshop_owner', False),
        'is_customer': getattr(user, 'is_verified_customer', False),
        'profile_url': reverse('accounts:profile'),
        'home_url': get_mh_app_home_url(user) if is_mh_app_user(user) else reverse('main:dashboard'),
    }
    if ctx['is_workshop_owner']:
        from workshop.services import get_user_workshop
        ctx['workshop'] = get_user_workshop(user)
    return ctx


def _verification_template(request, mh_template, legacy_template):
    from accounts.mh_app import is_mh_app_user
    if is_mh_app_user(request.user):
        return mh_template
    return legacy_template


def _send_email_verification_code(request, user):
    from django.conf import settings

    VerifyCode.objects.filter(user=user, subject='email', status=1).update(status=0)
    try:
        verify_code = VerifyCode.objects.create(user=user, subject='email')
    except Exception:
        return False, 'خطا در ایجاد کد تأیید.'

    data = {
        'user': user,
        'code': verify_code.code,
        'domain': request.get_host(),
        'site_name': 'مکانیک همراه',
    }
    email_body = get_template('accounts/email_verification_txt.html').render(data)
    from_email = settings.DEFAULT_FROM_EMAIL or 'Mecanic Hamrah <noreply@localhost>'
    try:
        msg = EmailMessage(
            'تأیید ایمیل — مکانیک همراه',
            email_body,
            from_email,
            [user.email],
        )
        msg.content_subtype = 'html'
        msg.send(fail_silently=False)
    except Exception:
        verify_code.status = 0
        verify_code.save(update_fields=['status'])
        return False, 'خطا در ارسال ایمیل. تنظیمات SMTP را بررسی کنید.'
    return True, ''


# ------------------------------ Phone verification ------------------------------
@login_required()
def phone_verification(request):
    template_name = 'accounts/phone_verification.html'
    context = {}

    if request.method == 'POST':
        the_user = request.user
        if not the_user.phone:
            messages.error(request, "تلفن همراه خود را در مشخصات فردی ثبت نمایید!")
            return redirect('accounts:phone-verification')
        
        send_verify_code = request.POST.get('send_verify_code', None)
        if send_verify_code == '1':
            try:
                new_vertify_code = VerifyCode.objects.create(user=the_user, subject="phone")
            except Exception as e:
                messages.error(request, "خطا در ایجاد کد تایید!")
                return redirect('accounts:phone-verification')
            
            data = {
                "receptor": the_user.phone,
                "token": new_vertify_code.code,
                "template": 'sdo-verify'
            }            
            
            if send_sms(data, 'phone_verify', the_user):
                return redirect('accounts:phone-verification-check')
            else:
                messages.error(request, "خطا در ارسال پیامک کد تایید!")
                return redirect('accounts:phone-verification')
                
    return render(request, template_name, context)


@login_required()
def phone_verification_check(request):
    template_name = 'accounts/phone_verification_check.html'
    context = {}

    if request.method == 'POST':
        verify_code = request.POST.get('verify_code', None)
        if verify_code:
            the_user = request.user
            verify = VerifyCode.objects.filter(user=the_user, subject='phone', status=1)
            if verify.exists():
                verify = verify.last()
                if verify.code == verify_code:
                    the_user.valid_phone = True
                    the_user.save()
                    verify.attempts += 1
                    verify.status = 2
                    verify.save()
                    return redirect("accounts:phone-verification")
                else:
                    verify.attempts += 1
                    if verify.attempts >= 5:
                        verify.status = 0
                    verify.save()
                    messages.error(request, "کد تایید نامعتبر است!")
                    return render(request, template_name, context)
            else:
                messages.error(request, "کد تایید منقضی شده است!")
                return redirect('accounts:phone-verification-check')
    return render(request, template_name, context)


# ------------------------------ Email verification ------------------------------
@login_required()
def email_verification(request):
    template_name = _verification_template(
        request,
        'accounts/mh_email_verification.html',
        'accounts/email_verification.html',
    )
    context = _verification_page_context(request, 'تأیید ایمیل')

    if request.method == 'POST':
        the_user = request.user
        if not the_user.email:
            messages.error(request, 'ابتدا ایمیل خود را در پروفایل ثبت کنید.')
            return redirect('accounts:email-verification')

        if request.POST.get('send_verify_code') == '1':
            ok, error = _send_email_verification_code(request, the_user)
            if ok:
                messages.success(request, f'کد تأیید به {the_user.email} ارسال شد.')
                return redirect('accounts:email-verification-check')
            messages.error(request, error)
            return redirect('accounts:email-verification')

    return render(request, template_name, context)


@login_required()
def email_verification_check(request):
    template_name = _verification_template(
        request,
        'accounts/mh_email_verification_check.html',
        'accounts/email_verification_check.html',
    )
    context = _verification_page_context(request, 'ورود کد تأیید ایمیل')

    if request.method == 'POST':
        verify_code = (request.POST.get('verify_code') or '').strip()
        if not verify_code:
            messages.error(request, 'کد تأیید را وارد کنید.')
            return render(request, template_name, context)

        the_user = request.user
        verify = VerifyCode.objects.filter(user=the_user, subject='email', status=1).order_by('-created_at').first()
        if not verify:
            messages.error(request, 'کد تأیید منقضی شده است. دوباره درخواست دهید.')
            return redirect('accounts:email-verification')

        if verify.code == verify_code:
            the_user.valid_email = True
            the_user.save(update_fields=['valid_email'])
            verify.attempts += 1
            verify.status = 2
            verify.save(update_fields=['attempts', 'status'])
            messages.success(request, 'ایمیل شما با موفقیت تأیید شد.')
            return redirect('accounts:profile')

        verify.attempts += 1
        if verify.attempts >= 5:
            verify.status = 0
        verify.save(update_fields=['attempts', 'status'])
        messages.error(request, 'کد تأیید نامعتبر است.')
        return render(request, template_name, context)

    return render(request, template_name, context)


@login_required
def user_version_update_view(request):
    if request.method != 'POST':
        return HttpResponse('only post method allowed', status=405)
    user = request.user
    latest = Version.objects.first()
    if latest:
        user.pwa_acknowledged_version = latest.number
    user.has_updated_version = True
    user.save()
    return HttpResponse('done')
