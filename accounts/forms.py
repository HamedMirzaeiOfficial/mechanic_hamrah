from django import forms
from accounts.models import User
from django.contrib.auth.forms import UserCreationForm
from accounts.validators import phone_number_validator, national_id_validator


class ProfileForm(forms.ModelForm):
    birth_date = forms.CharField(
        label='تاریخ تولد',
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'mh-form-control mh-jalali-date',
            'data-jdp': True,
            'autocomplete': 'off',
            'dir': 'ltr',
            'placeholder': '۱۴۰۴/۰۶/۰۵',
        }),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'gender', 'phone', 'email', 'avatar', 'birth_date']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'gender': forms.Select(attrs={'class': 'mh-form-control'}),
            'phone': forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'placeholder': '09121234567'}),
            'email': forms.EmailInput(attrs={'class': 'mh-form-control', 'dir': 'ltr', 'placeholder': 'email@example.com'}),
            'avatar': forms.FileInput(attrs={'class': 'mh-form-control', 'accept': '.png,.jpg,.jpeg'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = False
        if self.instance.pk and self.instance.birth_date:
            self.initial['birth_date'] = self.instance.birth_date.strftime('%Y/%m/%d')

    def clean_birth_date(self):
        value = (self.cleaned_data.get('birth_date') or '').strip()
        if not value:
            return None
        return value.replace('/', '-')

    def clean_email(self):
        value = self.cleaned_data.get('email')
        return value or None


class UserSignUpForm(UserCreationForm):

  class Meta:
      model = User
      fields = ['first_name', 'last_name', 'username']


  def __init__(self, *args, **kwargs):
      super(UserSignUpForm, self).__init__(*args, **kwargs)
      self.fields['first_name'].widget.attrs.update({'autofocus': 'autofocus'})
      self.fields['first_name'].required = True
      self.fields['last_name'].required = True
      self.fields['password1'].label = "کلمه عبور"
      self.fields['password2'].label = "تکرار کلمه عبور"
      self.fields['password2'].help_text = ""
      self.fields['username'].help_text = "یک نام کاربری جهت ورود به سایت انتخاب کنید."

    #   self.fields['email'].widget.attrs['class'] = 'dir_ltr'
    #   self.fields['phone'].widget.attrs['class'] = 'dir_ltr'
      self.fields['username'].widget.attrs['class'] = 'dir_ltr'
      self.fields['password1'].widget.attrs['class'] = 'dir_ltr'
      self.fields['password2'].widget.attrs['class'] = 'dir_ltr'


      for visible in self.visible_fields():
          visible.field.widget.attrs['title'] = ''


class MHPhoneForm(forms.Form):
    phone = forms.CharField(
        max_length=11,
        label='شماره موبایل',
        validators=[phone_number_validator],
        widget=forms.TextInput(attrs={'placeholder': '09121234567', 'dir': 'ltr'}),
    )


class MHPasswordLoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        label='نام کاربری یا موبایل',
        widget=forms.TextInput(attrs={
            'placeholder': '09301045025',
            'dir': 'ltr',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label='رمز عبور',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'رمز عبور',
            'dir': 'ltr',
            'autocomplete': 'current-password',
        }),
    )


class MHRegisterForm(forms.Form):
    phone = forms.CharField(
        max_length=11,
        validators=[phone_number_validator],
    )
    national_id = forms.CharField(
        max_length=10,
        validators=[national_id_validator],
    )


class MHWorkshopRegisterForm(MHRegisterForm):
    business_name = forms.CharField(max_length=200)
