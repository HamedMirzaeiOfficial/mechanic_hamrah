from django import forms
from django.utils.safestring import mark_safe
from django.template.loader import render_to_string

from .plate_utils import PLATE_LETTERS, plate_parts_or_empty
from .jalali_utils import format_jalali_date, jalali_today_str, parse_jalali_date_to_gregorian


class JalaliDateInput(forms.TextInput):
    def __init__(self, attrs=None):
        default_attrs = {
            'class': 'mh-form-control mh-jalali-date',
            'data-jdp': '',
            'autocomplete': 'off',
            'dir': 'ltr',
            'inputmode': 'none',
            'readonly': 'readonly',
            'placeholder': '۱۴۰۴/۰۶/۰۵',
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)


class JalaliDateField(forms.DateField):
    widget = JalaliDateInput

    def prepare_value(self, value):
        if value is None:
            return ''
        if isinstance(value, str):
            return value.replace('-', '/')
        return format_jalali_date(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None
        if hasattr(value, 'year'):
            return value
        parsed = parse_jalali_date_to_gregorian(value)
        if parsed is None:
            raise forms.ValidationError('تاریخ شمسی نامعتبر است. مثال: ۱۴۰۴/۰۶/۰۵')
        return parsed


class PlateInputWidget(forms.TextInput):
    template_name = 'mh/includes/plate_input.html'

    def __init__(self, attrs=None):
        default_attrs = {'class': 'mh-plate-input__hidden', 'autocomplete': 'off'}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['plate_parts'] = plate_parts_or_empty(value)
        context['plate_letters'] = PLATE_LETTERS
        return context

    def render(self, name, value, attrs=None, renderer=None):
        context = self.get_context(name, value, attrs or {})
        return mark_safe(render_to_string(self.template_name, context))
