from django import template
from django.contrib.humanize.templatetags.humanize import intcomma

from main.jalali_utils import format_jalali_date, format_jalali_datetime, to_persian_digits

register = template.Library()



@register.filter(name='jalali_date')
def jalali_date_filter(value, arg='%Y/%m/%d'):
    return format_jalali_date(value, arg)



@register.filter(name='jalali_datetime')
def jalali_datetime_filter(value, arg='%H:%M - %Y/%m/%d'):
    return format_jalali_datetime(value, arg)



@register.filter(name='persian_digits')
def persian_digits(value):
    """Convert ASCII digits in a value to Persian digits."""
    if value is None:
        return ''
    text = to_persian_digits(value)
    return text.replace(',', '٬').replace('.', '٫')



@register.filter(name='persian_intcomma')
def persian_intcomma(value, use_l10n=False):
    """Format number with thousand separators and Persian digits."""
    if value is None or value == '':
        return ''
    try:
        formatted = intcomma(value, use_l10n=use_l10n)
    except (TypeError, ValueError):
        formatted = str(value)
    return persian_digits(formatted)
