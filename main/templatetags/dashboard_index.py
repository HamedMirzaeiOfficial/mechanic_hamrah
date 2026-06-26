from django import template
from jalali_date import date2jalali
import datetime
from django.utils.safestring import mark_safe
from accounts.models import User
import jdatetime as basejdatetime


register = template.Library()


@register.filter
def convert_to_jalali(date):
    if isinstance(date, datetime.date):
        try:
            return date2jalali(date).strftime('%Y/%m/%d')
        except Exception:
            return date
    return date


@register.filter
def get_mood(mood_int):
    moods_dict = {
        "5": "happy",
        "4": "sleep",
        "3": "poker",
        "2": "sick",
        "1": "sad",
        "0": "angry",
    }
    try:
        return moods_dict[str(mood_int)]
    except Exception:
        return 'حال نامشخص'


@register.filter
def get__work_time_percent(user_pk):
    return 0


@register.filter
def get__predict_work_time_percent(user_pk):
    return 0


@register.filter
def get_day_name(weekday):
    names = ['دوشنبه', 'سه شنبه', 'چهارشنبه', 'پنج شنبه', 'جمعه', 'شنبه', 'یکشنبه']
    if isinstance(weekday, (datetime.date, datetime.datetime)):
        weekday = weekday.weekday()
    try:
        index = int(weekday)
    except (TypeError, ValueError):
        return ''
    return names[index] if 0 <= index < len(names) else ''


@register.filter
def get_jalali_day_name(weekday):
    names = ['شنبه', 'یک شنبه', 'دوشنبه', 'سه شنبه', 'چهارشنبه', 'پنج‌شنبه', 'جمعه']
    if isinstance(weekday, (datetime.date, datetime.datetime)):
        weekday = (weekday.weekday() + 2) % 7
    try:
        index = int(weekday)
    except (TypeError, ValueError):
        return ''
    return names[index] if 0 <= index < len(names) else ''


@register.simple_tag
def get_user_free_times(current_user_pk, user_pk, date, users_work_time):
    today = datetime.datetime.today().date()
    today_style_class = 'border border-dark' if today == date else ''
    work_time = 8
    free_time = 8
    jalali_date = date2jalali(date).strftime("%Y/%m/%d")
    if user_pk == current_user_pk:
        return mark_safe(
            f'<td dir="ltr" class="text-dark bg-light-green {today_style_class}">'
            f'{free_time} / {work_time}</td>'
        )
    return mark_safe(
        f'<td dir="ltr" class="text-dark bg-light-green {today_style_class}">'
        f'{free_time} / {work_time}</td>'
    )


@register.simple_tag
def get_user_free_times_for_dashboard(current_user_pk, date, users_work_time):
    today = datetime.datetime.today().date()
    today_style_class = 'border border-dark' if today == date else ''
    free_time = 8
    weekday = get_day_name(date.weekday())
    return mark_safe(
        f'<a class="col-md col-6 border align-self-center p-2 text-center text-dark bg-light-green {today_style_class}">'
        f'<span>{free_time}</span><br><span>{weekday}</span>'
        f'{" (امروز)" if date == today else ""}</a>'
    )
