# forms.py
from django import forms
from django.db.models import Q
from .models import (
    CostCenter,
    FinancialAccount,
    FinancialEntry,
    PreInvoice,
    Transaction,
    UserSalaryHistory,
    users_queryset_for_salary_history_admin,
)
from sdo.models import Project
import jdatetime as basejdatetime


class TransactionForm(forms.ModelForm):
    date = forms.CharField(max_length=100, label='تاریخ تراکنش')
    class Meta:
        model = Transaction
        fields = ['title', 'type', 'amount', 'factor', 'cost_center', 'project', 'description', 'date']

    def __init__(self, *args, **kwargs):
        super(TransactionForm, self).__init__(*args, **kwargs)
        self.fields['cost_center'].queryset = CostCenter.objects.all()
        self.fields['project'].queryset = Project.objects.all()
    
    def clean_date(self):
        return self.cleaned_data['date'].replace('/', '-')
    
    
class CostCenterUpdateForm(forms.ModelForm):
    class Meta:
        model = CostCenter
        fields = ('title', )


class FinancialAccountForm(forms.ModelForm):
    class Meta:
        model = FinancialAccount
        fields = ('title', 'account_type', 'account_number', 'holder_user', 'description', 'is_active')

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from accounts.models import User
        qs = User.objects.filter(is_active=True)
        if self.user and getattr(self.user, 'org', None):
            qs = qs.filter(org=self.user.org)
        self.fields['holder_user'].queryset = qs.order_by('first_name', 'last_name', 'username')
        self.fields['holder_user'].required = False

    def clean_holder_user(self):
        holder_user = self.cleaned_data.get('holder_user')
        if not holder_user:
            return holder_user
        if self.user and getattr(self.user, 'org_id', None) and holder_user.org_id != self.user.org_id:
            raise forms.ValidationError('فقط می‌توانید کاربر همان سازمان را انتخاب کنید.')
        return holder_user


class FinancialEntryForm(forms.ModelForm):
    date = forms.CharField(label='تاریخ', required=True)
    
    class Meta:
        model = FinancialEntry
        fields = (
            'title',
            'project',
            'entry_type',
            'official_type',
            'invoice_number',
            'amount',
            'date',
            'description',
            'labels',
            'account',
            'to_account',
        )
    
    def clean_date(self):
        date_str = self.cleaned_data.get('date', '').strip()
        if not date_str:
            raise forms.ValidationError('لطفا تاریخ را وارد کنید')
        
        try:
            # Parse date string in 'YYYY/MM/DD' format to a date object (same method as work/views.py)
            year, month, day = map(int, date_str.split('/'))
            return basejdatetime.date(year, month, day).togregorian()
        except (ValueError, TypeError) as e:
            raise forms.ValidationError('تاریخ وارد شده معتبر نیست. فرمت صحیح: YYYY/MM/DD')
        except Exception as e:
            raise forms.ValidationError(f'خطا در تبدیل تاریخ: {str(e)}')
    
    def clean_amount(self):
        amount_str = self.cleaned_data.get('amount')
        if amount_str:
            # If it's a string, remove commas
            if isinstance(amount_str, str):
                amount_str = amount_str.replace(',', '').replace('،', '').strip()
                try:
                    amount = int(amount_str)
                    if amount <= 0:
                        raise forms.ValidationError('مبلغ باید بیشتر از صفر باشد')
                    return amount
                except (ValueError, TypeError):
                    raise forms.ValidationError('مبلغ وارد شده معتبر نیست')
        return amount_str

    def clean(self):
        cleaned_data = super().clean()
        entry_type = cleaned_data.get('entry_type')
        account = cleaned_data.get('account')
        to_account = cleaned_data.get('to_account')

        # Only transfer entries use destination account ("به حساب")
        if entry_type == 'transfer':
            if not account:
                self.add_error('account', 'لطفا «از حساب» را انتخاب کنید')
            if not to_account:
                self.add_error('to_account', 'لطفا «به حساب» را انتخاب کنید')
        else:
            # Prevent persisting stale to_account when switching type
            cleaned_data['to_account'] = None

        return cleaned_data


class UserSalaryHistoryForm(forms.ModelForm):
    date_from = forms.CharField(label='از تاریخ', required=True)
    date_to = forms.CharField(label='تا تاریخ', required=False)

    def __init__(self, *args, request_user=None, **kwargs):
        self._request_user = request_user
        super().__init__(*args, **kwargs)
        if request_user is not None:
            self.fields['user'].queryset = users_queryset_for_salary_history_admin(request_user)
    
    class Meta:
        model = UserSalaryHistory
        fields = ('user', 'salary', 'monthly_insurance', 'date_from', 'date_to', 'description')

    def _clean_amount_field(self, field_name, field_label):
        value = self.cleaned_data.get(field_name)
        if value is None or value == '':
            return 0
        if isinstance(value, str):
            value = value.replace(',', '').replace('،', '').strip()
            if not value:
                return 0
        try:
            amount = int(value)
            if amount < 0:
                raise forms.ValidationError(f'{field_label} نمی‌تواند منفی باشد')
            return amount
        except (ValueError, TypeError):
            raise forms.ValidationError(f'{field_label} وارد شده معتبر نیست')

    def clean_salary(self):
        return self._clean_amount_field('salary', 'حقوق')

    def clean_monthly_insurance(self):
        return self._clean_amount_field('monthly_insurance', 'بیمه ماهانه')

    def clean_user(self):
        u = self.cleaned_data.get('user')
        ru = getattr(self, '_request_user', None)
        if not u or not ru or (ru.is_superuser and not ru.org_id):
            return u
        if ru.org_id and u.org_id != ru.org_id:
            raise forms.ValidationError('فقط می‌توانید برای کاربران همان سازمان رکورد ثبت کنید.')
        if not ru.org_id:
            raise forms.ValidationError('سازمان شما مشخص نیست.')
        return u
    
    def clean_date_from(self):
        date_str = self.cleaned_data.get('date_from', '').strip()
        if not date_str:
            raise forms.ValidationError('لطفا تاریخ شروع را وارد کنید')
        
        try:
            # Parse Jalali date string in 'YYYY/MM/DD' format and convert to gregorian
            # DateField stores as gregorian date in DB
            year, month, day = map(int, date_str.split('/'))
            return basejdatetime.date(year, month, day).togregorian()
        except (ValueError, TypeError) as e:
            raise forms.ValidationError('تاریخ شروع معتبر نیست. فرمت صحیح: YYYY/MM/DD')
        except Exception as e:
            raise forms.ValidationError(f'خطا در تبدیل تاریخ شروع: {str(e)}')
    
    def clean_date_to(self):
        date_str = self.cleaned_data.get('date_to', '').strip()
        if not date_str:
            return None
        
        try:
            # Parse Jalali date string in 'YYYY/MM/DD' format and convert to gregorian
            # DateField stores as gregorian date in DB
            year, month, day = map(int, date_str.split('/'))
            return basejdatetime.date(year, month, day).togregorian()
        except (ValueError, TypeError) as e:
            raise forms.ValidationError('تاریخ پایان معتبر نیست. فرمت صحیح: YYYY/MM/DD')
        except Exception as e:
            raise forms.ValidationError(f'خطا در تبدیل تاریخ پایان: {str(e)}')
    
    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        
        if date_from and date_to and date_to < date_from:
            raise forms.ValidationError('تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد')
        
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        # Dates are already converted in clean_date_from() and clean_date_to()
        # Django automatically assigns cleaned_data values to instance fields with same names
        # But we need to ensure dates are set correctly
        if 'date_from' in self.cleaned_data:
            instance.date_from = self.cleaned_data['date_from']
        if 'date_to' in self.cleaned_data:
            instance.date_to = self.cleaned_data['date_to']
        
        if commit:
            instance.save()
        return instance


class PreInvoiceForm(forms.ModelForm):
    invoice_date = forms.CharField(label='تاریخ فاکتور', required=True)
    payment_completed_at = forms.CharField(label='تاریخ تکمیل پرداخت', required=False)

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        project_qs = Project.objects.all()
        if self.user:
            user_org = getattr(self.user, 'org', None)
            if self.user.is_superuser and not user_org:
                project_qs = Project.objects.filter(is_active=True)
            elif user_org:
                project_qs = Project.objects.filter(is_active=True, created_by__org=user_org)
                if not self.user.is_superuser and not self.user.is_main_manager:
                    is_project_manager = project_qs.filter(created_by=self.user).exists()
                    if is_project_manager:
                        project_qs = project_qs.filter(
                            Q(created_by=self.user) | Q(invited_users=self.user)
                        ).distinct()
                    else:
                        project_qs = project_qs.filter(invited_users=self.user).distinct()
            else:
                project_qs = Project.objects.none()
        self.fields['project'].queryset = project_qs.order_by('title')
        self.fields['fiscal_year'].widget = forms.Select(attrs={'class': 'modern-input modern-select'})
        self.fields['official_type'].widget = forms.Select(attrs={'class': 'modern-input modern-select'})
        if self.instance.pk and getattr(self.instance, 'payment_completed_at', None):
            pd = self.instance.payment_completed_at
            if hasattr(pd, 'strftime'):
                self.fields['payment_completed_at'].initial = pd.strftime('%Y/%m/%d')
        # Make some fields optional
        self.fields['invoice_number'].required = False
        self.fields['tax_deducted'].required = False
        self.fields['performance_bond_insurance'].required = False
        self.fields['insurance'].required = False
        self.fields['taxpayer_system_details'].required = False
        self.fields['letter_number'].required = False
    
    class Meta:
        model = PreInvoice
        fields = (
            'proforma_invoice_number', 'invoice_number', 'invoice_date', 'fiscal_year', 'official_type',
            'invoice_title', 'client_company', 'amount', 'tax_deducted',
            'performance_bond_insurance', 'insurance', 'vat', 'invoice_amount_with_vat',
            'receivable_amount', 'taxpayer_system_details',
            'physical_copy_status', 'letter_number', 'project', 'payment_status', 'payment_completed_at',
        )
    
    def clean_invoice_date(self):
        date_str = self.cleaned_data.get('invoice_date', '').strip()
        if not date_str:
            raise forms.ValidationError('لطفا تاریخ فاکتور را وارد کنید')
        
        try:
            year, month, day = map(int, date_str.split('/'))
            return basejdatetime.date(year, month, day).togregorian()
        except (ValueError, TypeError) as e:
            raise forms.ValidationError('تاریخ فاکتور معتبر نیست. فرمت صحیح: YYYY/MM/DD')
        except Exception as e:
            raise forms.ValidationError(f'خطا در تبدیل تاریخ فاکتور: {str(e)}')
    
    def clean_amount_field(self, field_name, field_label):
        """Helper method to clean amount fields"""
        amount_str = self.cleaned_data.get(field_name)
        if amount_str is None or amount_str == '':
            return None
        
        if isinstance(amount_str, str):
            amount_str = amount_str.replace(',', '').replace('،', '').strip()
            if not amount_str:
                return None
            try:
                amount = int(amount_str)
                if amount < 0:
                    raise forms.ValidationError(f'{field_label} نمی‌تواند منفی باشد')
                return amount
            except (ValueError, TypeError):
                raise forms.ValidationError(f'{field_label} وارد شده معتبر نیست')
        return amount_str
    
    def clean_amount(self):
        return self.clean_amount_field('amount', 'مبالغ')
    
    def clean_tax_deducted(self):
        return self.clean_amount_field('tax_deducted', 'مالیات کسر شده')
    
    def clean_performance_bond_insurance(self):
        return self.clean_amount_field('performance_bond_insurance', 'حسن انجام کار بیمه')
    
    def clean_vat(self):
        return self.clean_amount_field('vat', 'ارزش افزوده')
    
    def clean_invoice_amount_with_vat(self):
        return self.clean_amount_field('invoice_amount_with_vat', 'مبلغ فاکتور با احتساب ارزش افزوده')
    
    def clean_receivable_amount(self):
        return self.clean_amount_field('receivable_amount', 'مبلغ دریافتنی')

    def clean_payment_completed_at(self):
        raw = self.cleaned_data.get('payment_completed_at')
        if raw is None:
            raw = ''
        if isinstance(raw, str):
            date_str = raw.strip()
        else:
            date_str = ''
        payment_status = self.cleaned_data.get('payment_status')
        if payment_status is None:
            payment_status = self.data.get('payment_status')
        if payment_status != 'paid':
            return None
        if not date_str:
            from django.utils import timezone
            return timezone.now().date()
        try:
            year, month, day = map(int, date_str.split('/'))
            return basejdatetime.date(year, month, day).togregorian()
        except (ValueError, TypeError):
            raise forms.ValidationError('تاریخ تکمیل پرداخت معتبر نیست. فرمت: YYYY/MM/DD')

    def clean(self):
        cleaned_data = super().clean()
        amount = cleaned_data.get('amount')
        official_type = cleaned_data.get('official_type')
        project = cleaned_data.get('project')
        if project and self.user:
            user_org = getattr(self.user, 'org', None)
            if user_org and getattr(project.created_by, 'org_id', None) != user_org.id:
                self.add_error('project', 'فقط می‌توانید پروژه‌های همان سازمان را انتخاب کنید.')
        if amount is not None:
            amount_int = amount if isinstance(amount, int) else None
            if amount_int is None and isinstance(amount, str):
                try:
                    amount_int = int(amount.replace(',', '').replace('،', '').strip())
                except (ValueError, TypeError):
                    amount_int = None
            if amount_int is not None and amount_int >= 0:
                vat_value = cleaned_data.get('vat')
                insurance_value = cleaned_data.get('insurance')
                invoice_with_vat_value = cleaned_data.get('invoice_amount_with_vat')

                if official_type == 'unofficial':
                    # For unofficial invoices, preserve manual values and default to zero when omitted.
                    cleaned_data['vat'] = 0 if vat_value is None else vat_value
                    cleaned_data['insurance'] = 0 if insurance_value is None else insurance_value
                    cleaned_data['invoice_amount_with_vat'] = amount_int if invoice_with_vat_value is None else invoice_with_vat_value
                else:
                    # For official invoices, only auto-calculate if user left fields empty.
                    if vat_value is None:
                        cleaned_data['vat'] = int(round(amount_int * 0.10))
                    if insurance_value is None:
                        cleaned_data['insurance'] = int(round(amount_int * 0.1667))
                    if invoice_with_vat_value is None:
                        cleaned_data['invoice_amount_with_vat'] = amount_int + (cleaned_data.get('vat') or 0)
        ps = cleaned_data.get('payment_status')
        if ps != 'paid':
            cleaned_data['payment_completed_at'] = None
        # تایید/رد مالی فقط برای «پرداخت شده» معنا دارد؛ با برگشت به پرداخت‌نشده/جزئی باید برداشته شود.
        if ps is not None and ps != 'paid':
            self.instance.finance_status = 'open'
            self.instance.finance_status_updated_at = None
        return cleaned_data
