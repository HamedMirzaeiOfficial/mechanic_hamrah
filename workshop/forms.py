from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from main.plate_utils import normalize_plate
from main.widgets import PlateInputWidget, JalaliDateField

from .models import (
    Workshop, WorkshopCustomer, Vehicle, Invoice, InvoiceItem, VehicleServicePlan,
    WorkshopExpense, BusinessCategory, WorkshopSmsConfig, WorkshopCustomerSegment,
    ServiceReminder,
)
from .widgets import IconCheckboxSelectMultiple


class WorkshopSettingsForm(forms.ModelForm):
    categories = forms.ModelMultipleChoiceField(
        queryset=BusinessCategory.objects.filter(is_active=True).order_by('ordering', 'title'),
        widget=IconCheckboxSelectMultiple(),
        required=False,
        label='دسته کسب‌وکار',
    )

    class Meta:
        model = Workshop
        fields = ('name', 'phone', 'city', 'address', 'working_hours', 'categories')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'phone': forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr'}),
            'city': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً تهران'}),
            'address': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
            'working_hours': forms.TextInput(attrs={'class': 'mh-form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = self.fields['categories'].queryset
        self.fields['categories'].widget.icon_map = {
            c.pk: (c.icon or 'fa-store') for c in qs
        }

    def save(self, commit=True):
        workshop = super().save(commit=commit)
        if commit:
            from workshop.services import sync_workshop_legacy_service_type
            sync_workshop_legacy_service_type(workshop)
        return workshop


class CustomerForm(forms.ModelForm):
    class Meta:
        model = WorkshopCustomer
        fields = ('full_name', 'phone', 'notes', 'segments')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'phone': forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'placeholder': '09xxxxxxxxx'}),
            'notes': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
            'segments': IconCheckboxSelectMultiple(),
        }

    def __init__(self, workshop, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = workshop.customer_segments.all().order_by('name')
        self.fields['segments'].queryset = qs
        self.fields['segments'].required = False
        self.fields['segments'].widget.icon_map = {
            s.pk: 'fa-users' for s in qs
        }


class ServiceReminderForm(forms.ModelForm):
    due_date = JalaliDateField(required=False, label='تاریخ سررسید')

    class Meta:
        model = ServiceReminder
        fields = ('customer', 'vehicle', 'title', 'due_date', 'due_km')
        widgets = {
            'customer': forms.Select(attrs={'class': 'mh-form-control'}),
            'vehicle': forms.Select(attrs={'class': 'mh-form-control'}),
            'title': forms.TextInput(attrs={
                'class': 'mh-form-control',
                'placeholder': 'مثلاً تعویض روغن',
            }),
            'due_km': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 0}),
        }

    def __init__(self, workshop, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.workshop = workshop
        self.fields['customer'].queryset = workshop.customers.filter(is_active=True).order_by('full_name')
        self.fields['customer'].required = False
        self.fields['customer'].empty_label = 'بدون مشتری'
        self.fields['vehicle'].queryset = Vehicle.objects.filter(
            customer__workshop=workshop,
        ).select_related('customer')
        self.fields['vehicle'].required = False
        self.fields['vehicle'].empty_label = 'بدون خودرو'
        self.fields['due_km'].required = False

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('due_date') and not cleaned.get('due_km'):
            raise ValidationError('حداقل تاریخ یا کیلومتر سررسید را مشخص کنید.')
        vehicle = cleaned.get('vehicle')
        customer = cleaned.get('customer')
        if vehicle and customer and vehicle.customer_id != customer.pk:
            raise ValidationError('خودرو متعلق به مشتری انتخاب‌شده نیست.')
        if vehicle and not customer:
            cleaned['customer'] = vehicle.customer
        return cleaned

    def save(self, commit=True):
        reminder = super().save(commit=False)
        reminder.workshop = self.workshop
        if commit:
            reminder.save()
        return reminder


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ('customer', 'vehicle', 'status', 'notes')
        widgets = {
            'customer': forms.Select(attrs={'class': 'mh-form-control'}),
            'vehicle': forms.Select(attrs={'class': 'mh-form-control'}),
            'status': forms.Select(attrs={'class': 'mh-form-control'}),
            'notes': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
        }

    def __init__(self, workshop, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = workshop.customers.filter(is_active=True).order_by('full_name')
        self.fields['vehicle'].queryset = Vehicle.objects.filter(customer__workshop=workshop).select_related('customer')
        self.fields['vehicle'].required = False
        self.fields['vehicle'].empty_label = 'بدون خودرو'
        self.fields['status'].help_text = 'پیش‌فرض پرداخت‌شده است؛ در صورت نیاز «در انتظار» را انتخاب کنید.'
        if not self.instance.pk:
            self.fields['status'].initial = Invoice.STATUS_PAID


class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ('title', 'quantity', 'unit_price')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'شرح خدمت یا قطعه'}),
            'quantity': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 1}),
            'unit_price': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 0, 'placeholder': 'تومان'}),
        }


InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class WorkshopReviewForm(forms.Form):
    rating = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 1, 'max': 5}),
        label='امتیاز (۱ تا ۵)',
    )
    comment = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2, 'placeholder': 'نظر شما (اختیاری)'}),
        label='نظر',
    )


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ('customer', 'plate', 'brand', 'model', 'year', 'current_km')
        widgets = {
            'customer': forms.Select(attrs={'class': 'mh-form-control'}),
            'plate': PlateInputWidget(),
            'brand': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'model': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'year': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 1350, 'max': 1410}),
            'current_km': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 0}),
        }

    def __init__(self, workshop, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = workshop.customers.filter(is_active=True).order_by('full_name')

    def clean_plate(self):
        plate = self.cleaned_data.get('plate')
        normalized, error = normalize_plate(plate)
        if error:
            raise ValidationError(error)
        return normalized


class VehicleServicePlanForm(forms.ModelForm):
    last_service_date = JalaliDateField(required=False, label='تاریخ آخرین سرویس')

    class Meta:
        model = VehicleServicePlan
        fields = (
            'service_type', 'custom_title', 'interval_km', 'interval_months',
            'last_service_km', 'last_service_date', 'notes', 'is_active',
        )
        widgets = {
            'service_type': forms.Select(attrs={'class': 'mh-form-control'}),
            'custom_title': forms.TextInput(attrs={
                'class': 'mh-form-control mh-service-custom-title',
                'placeholder': 'مثلاً تعویض تسمه دینام',
            }),
            'interval_km': forms.NumberInput(attrs={
                'class': 'mh-form-control', 'min': 0, 'placeholder': '۵۰۰۰',
            }),
            'interval_months': forms.NumberInput(attrs={
                'class': 'mh-form-control', 'min': 0, 'placeholder': '۶',
            }),
            'last_service_km': forms.NumberInput(attrs={
                'class': 'mh-form-control', 'min': 0, 'placeholder': 'کیلومتر فعلی',
            }),
            'notes': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 1, 'placeholder': 'یادداشت اختیاری'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'mh-checkbox__input'}),
        }


SERVICE_PLAN_PRESETS = [
    {'type': VehicleServicePlan.SERVICE_OIL, 'interval_km': 5000, 'interval_months': 6},
    {'type': VehicleServicePlan.SERVICE_OIL_FILTER, 'interval_km': 10000, 'interval_months': 12},
    {'type': VehicleServicePlan.SERVICE_AIR_FILTER, 'interval_km': 15000, 'interval_months': 12},
    {'type': VehicleServicePlan.SERVICE_BRAKE, 'interval_km': 30000, 'interval_months': 24},
    {'type': VehicleServicePlan.SERVICE_SPARK, 'interval_km': 20000, 'interval_months': 12},
]


VehicleServicePlanFormSet = inlineformset_factory(
    Vehicle,
    VehicleServicePlan,
    form=VehicleServicePlanForm,
    extra=2,
    can_delete=True,
)


class WorkshopSmsCampaignForm(forms.Form):
    TEMPLATE_APP_PROMO = 'app_promo'
    TEMPLATE_OIL = 'oil_reminder'
    TEMPLATE_CAR_READY = 'car_ready'
    TEMPLATE_BIRTHDAY = 'birthday'
    TEMPLATE_CUSTOM = 'custom'

    TEMPLATE_CHOICES = (
        (TEMPLATE_APP_PROMO, 'دعوت به اپ مکانیک همراه'),
        (TEMPLATE_OIL, 'یادآور تعویض روغن'),
        (TEMPLATE_CAR_READY, 'آماده شدن خودرو'),
        (TEMPLATE_BIRTHDAY, 'تبریک تولد'),
        (TEMPLATE_CUSTOM, 'متن دلخواه'),
    )

    template = forms.ChoiceField(
        choices=TEMPLATE_CHOICES,
        widget=forms.RadioSelect,
        label='قالب پیام',
        initial=TEMPLATE_APP_PROMO,
    )
    customers = forms.ModelMultipleChoiceField(
        queryset=WorkshopCustomer.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='مشتریان',
    )
    send_to_all = forms.BooleanField(
        required=False,
        initial=False,
        label='ارسال به همه مشتریان فعال',
    )
    send_to_segment = forms.BooleanField(
        required=False,
        initial=False,
        label='ارسال به یک دسته مشتری',
    )
    segment = forms.ModelChoiceField(
        queryset=WorkshopCustomerSegment.objects.none(),
        required=False,
        empty_label='انتخاب دسته',
        label='دسته مشتری',
        widget=forms.Select(attrs={'class': 'mh-form-control'}),
    )
    custom_message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 4, 'placeholder': 'متن پیامک...'}),
        label='متن دلخواه',
    )

    def __init__(self, workshop, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.workshop = workshop
        self.fields['customers'].queryset = workshop.customers.filter(is_active=True).order_by('full_name')
        self.fields['segment'].queryset = workshop.customer_segments.all().order_by('name')

    def clean(self):
        cleaned = super().clean()
        send_all = cleaned.get('send_to_all')
        send_segment = cleaned.get('send_to_segment')
        segment = cleaned.get('segment')
        customers = cleaned.get('customers')
        template = cleaned.get('template')
        custom_message = (cleaned.get('custom_message') or '').strip()

        selected_modes = sum([bool(send_all), bool(send_segment), bool(customers)])
        if selected_modes == 0:
            raise forms.ValidationError(
                'یکی از گزینه‌های «همه مشتریان»، «دسته مشتری» یا انتخاب دستی را مشخص کنید.'
            )
        if selected_modes > 1:
            raise forms.ValidationError('فقط یک روش انتخاب مخاطب را فعال کنید.')

        if send_segment and not segment:
            raise forms.ValidationError('دسته مشتری را انتخاب کنید.')

        if template == self.TEMPLATE_CUSTOM and not custom_message:
            raise forms.ValidationError('برای قالب متن دلخواه، متن پیام را وارد کنید.')

        return cleaned


class WorkshopSmsConfigForm(forms.ModelForm):
    api_key = forms.CharField(
        required=False,
        label='کلید API / توکن',
        widget=forms.PasswordInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'autocomplete': 'new-password'}),
    )
    api_secret = forms.CharField(
        required=False,
        label='رمز / Secret',
        widget=forms.PasswordInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'autocomplete': 'new-password'}),
    )

    class Meta:
        model = WorkshopSmsConfig
        fields = ('provider', 'api_key', 'api_secret', 'username', 'sender_line', 'is_enabled')
        widgets = {
            'provider': forms.Select(attrs={'class': 'mh-form-control'}),
            'username': forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr'}),
            'sender_line': forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'placeholder': '3000xxxx'}),
            'is_enabled': forms.CheckboxInput(attrs={'class': 'mh-checkbox__input'}),
        }

    def __init__(self, *args, **kwargs):
        self.existing_config = kwargs.pop('existing_config', None)
        super().__init__(*args, **kwargs)
        if self.existing_config and self.existing_config.api_key:
            self.fields['api_key'].help_text = f'ذخیره‌شده: {self.existing_config.masked_api_key()}'
        if self.existing_config and self.existing_config.api_secret:
            self.fields['api_secret'].help_text = 'برای تغییر، رمز جدید وارد کنید.'

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('is_enabled'):
            return cleaned
        provider = cleaned.get('provider')
        api_key = (cleaned.get('api_key') or '').strip()
        api_secret = (cleaned.get('api_secret') or '').strip()
        username = (cleaned.get('username') or '').strip()
        if self.existing_config:
            if not api_key:
                api_key = self.existing_config.api_key
            if not api_secret:
                api_secret = self.existing_config.api_secret
        if provider == WorkshopSmsConfig.PROVIDER_MELIPAYAMAK:
            if not username or not api_secret:
                raise forms.ValidationError('نام کاربری و رمز ملی‌پیامک الزامی است.')
        elif not api_key:
            raise forms.ValidationError('کلید API الزامی است.')
        cleaned['api_key'] = api_key
        cleaned['api_secret'] = api_secret
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        api_key = self.cleaned_data.get('api_key')
        api_secret = self.cleaned_data.get('api_secret')
        if api_key:
            instance.api_key = api_key
        if api_secret:
            instance.api_secret = api_secret
        if commit:
            instance.save()
        return instance


class WorkshopCustomerSegmentForm(forms.ModelForm):
    class Meta:
        model = WorkshopCustomerSegment
        fields = ('name', 'description', 'color')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً مشتریان VIP'}),
            'description': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'توضیح کوتاه'}),
            'color': forms.TextInput(attrs={'class': 'mh-form-control', 'type': 'color'}),
        }


class WorkshopSmsSubscriptionRequestForm(forms.Form):
    plan_id = forms.ChoiceField(
        label='پلن اشتراک',
        widget=forms.RadioSelect(attrs={'class': 'mh-sms-plan-radio'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        plans = getattr(settings, 'WORKSHOP_SMS_PLANS', [])
        self.fields['plan_id'].choices = [
            (plan['id'], plan['name']) for plan in plans
        ]
        if plans:
            self.fields['plan_id'].initial = plans[0]['id']


class WorkshopExpenseForm(forms.ModelForm):
    expense_date = JalaliDateField(label='تاریخ هزینه')

    class Meta:
        model = WorkshopExpense
        fields = ('title', 'category', 'amount', 'expense_date', 'payment_method', 'vendor', 'notes')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً اجاره کارگاه'}),
            'category': forms.Select(attrs={'class': 'mh-form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 0, 'placeholder': 'تومان'}),
            'payment_method': forms.Select(attrs={'class': 'mh-form-control'}),
            'vendor': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'notes': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get('expense_date') and not self.instance.pk:
            from main.jalali_utils import jalali_today_str
            self.fields['expense_date'].initial = jalali_today_str()
