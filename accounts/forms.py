from django import forms
from accounts.models import User
from django.contrib.auth.forms import UserCreationForm


class ProfileForm(forms.ModelForm):
  birth_date = forms.CharField()
  
  class Meta:
    model = User
    fields = ['username', 'first_name', 'last_name', 'gender', \
    'phone', 'email', 'avatar', 'role', 'birth_date']

  def clean_birth_date(self):
    return self.cleaned_data['birth_date'].replace('/', '-')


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