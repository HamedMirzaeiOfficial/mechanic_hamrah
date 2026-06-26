from django import template

from main.jalali_utils import format_jalali_date, format_jalali_datetime

register = template.Library()


@register.filter(name='jalali_date')
def jalali_date_filter(value, arg='%Y/%m/%d'):
    return format_jalali_date(value, arg)


@register.filter(name='jalali_datetime')
def jalali_datetime_filter(value, arg='%H:%M - %Y/%m/%d'):
    return format_jalali_datetime(value, arg)
