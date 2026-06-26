from django import forms
from .models import Board, BoardTask
from sdo.models import Project
from accounts.models import User
import jdatetime as basejdatetime


class BoardForm(forms.ModelForm):
    class Meta:
        model = Board
        fields = ('project', 'title', 'description')
        widgets = {
            'project': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'عنوان برد را وارد کنید'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'توضیحات (اختیاری)'}),
        }


class BoardTaskForm(forms.ModelForm):
    due_date = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control text-center',
            'data-jdp': '',
            'autocomplete': 'off',
            'placeholder': 'انتخاب تاریخ (مثال: 1404/12/01)',
        })
    )

    class Meta:
        model = BoardTask
        fields = ('title', 'description', 'assigned_to', 'priority', 'due_date', 'status')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'عنوان کار را وارد کنید'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'توضیحات کار (اختیاری)'}),
            'assigned_to': forms.Select(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        board = kwargs.pop('board', None)
        super().__init__(*args, **kwargs)
        if board:
            project = board.project
            members = project.get_members()
            self.fields['assigned_to'].queryset = User.objects.filter(
                id__in=[m.id for m in members]
            ).distinct()
        if self.instance and self.instance.pk and self.instance.due_date:
            try:
                if hasattr(self.instance.due_date, 'togregorian'):
                    self.fields['due_date'].initial = self.instance.due_date.strftime('%Y/%m/%d')
                else:
                    due_greg = self.instance.due_date
                    self.fields['due_date'].initial = basejdatetime.date.fromgregorian(date=due_greg).strftime('%Y/%m/%d')
            except Exception:
                self.fields['due_date'].initial = ''

    def clean_due_date(self):
        raw_due_date = self.cleaned_data.get('due_date')
        if not raw_due_date:
            return None

        # If already date-like (for non-jdp submissions), return as is.
        if hasattr(raw_due_date, 'year') and hasattr(raw_due_date, 'month') and hasattr(raw_due_date, 'day') and not isinstance(raw_due_date, str):
            return raw_due_date

        value = str(raw_due_date).strip().replace('-', '/')
        persian_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')
        arabic_digits = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
        value = value.translate(persian_digits).translate(arabic_digits)
        try:
            year, month, day = map(int, value.split('/'))
            jalali_date = basejdatetime.date(year, month, day)
            return jalali_date.togregorian()
        except Exception:
            raise forms.ValidationError('فرمت تاریخ نامعتبر است. نمونه صحیح: 1404/12/01')

