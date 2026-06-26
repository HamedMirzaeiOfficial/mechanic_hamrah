from django import template
from jalali_date import datetime2jalali, date2jalali
import datetime
from django.db.models import *
from sdo.models import SubTask
from django.utils import timezone
from django.utils.safestring import mark_safe
from jalali_date import datetime2jalali, date2jalali
from accounts.models import User
import jdatetime as basejdatetime
from work.models import WorkTask, WorkDay


register = template.Library()

@register.filter
def convert_to_jalali(date):
    if isinstance(date, datetime.date):
        try:
            jalali_date = date2jalali(date).strftime('%Y/%m/%d')
        except Exception as e:
            return date
        else:
            return jalali_date
    return date


@register.filter
def get_mood(mood_int):
    print(mood_int)
    moods_dict = {
            "5": "happy",
            "4": "sleep",
            "3": "poker",
            "2": "sick",
            "1": "sad",
            "0": "angry"
    }
    try:
        return moods_dict[str(mood_int)]
    except:
        return 'حال نامشخص'


@register.filter
def get__work_time_percent(user_pk):
    today = datetime.datetime.today().date()
    today_jalali = basejdatetime.date.fromgregorian(date=today)
    current_year = today_jalali.year
    current_month = today_jalali.month
    first_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1)
    first_of_the_month = first_of_the_month.togregorian()
    
    user = User.objects.get(id=user_pk)
    current_month_priority = user.assigned_work_tasks.filter(Q(deadline__gte=first_of_the_month) & Q(is_done=True)).\
            aggregate(Sum('priority'))['priority__sum']
    if current_month_priority is None:
        current_month_priority = 0
    user_work_target = user.week_priority_target * 4

    return (current_month_priority / user_work_target) * 100


@register.filter
def get__predict_work_time_percent(user_pk):
    today = datetime.datetime.today().date()
    today_jalali = basejdatetime.date.fromgregorian(date=today)
    current_year = today_jalali.year
    current_month = today_jalali.month
    first_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1)
    first_of_the_month = first_of_the_month.togregorian()
    
    user = User.objects.get(id=user_pk)
    current_month_priority = user.assigned_work_tasks.exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected')).filter(Q(deadline__gte=first_of_the_month)).\
            aggregate(Sum('priority'))['priority__sum']
    if current_month_priority is None:
        current_month_priority = 0
    user_work_target = user.week_priority_target * 4

    return (current_month_priority / user_work_target) * 100



@register.filter
def get_day_name(weekday):
    if weekday == 0:
        return 'دوشنبه'
    elif weekday == 1:
        return 'سه شنبه'
    elif weekday == 2:
        return 'چهارشنبه'
    elif weekday == 3:
        return 'پنج شنبه'
    elif weekday == 4:
        return 'جمعه'
    elif weekday == 5:
        return 'شنبه'
    elif weekday == 6:
        return 'یکشنبه'
    else:
        return ''

@register.filter
def get_jalali_day_name(weekday):
    if weekday == 0:
        return 'شنبه'
    elif weekday == 1:
        return 'یک شنبه'
    elif weekday == 2:
        return 'دوشنبه'
    elif weekday == 3:
        return 'سه شنبه'
    elif weekday == 4:
        return 'چهارشنبه'
    elif weekday == 5:
        return 'پنج‌شنبه'
    elif weekday == 6:
        return 'جمعه'
    else:
        return ''


@register.simple_tag
def get_user_free_times(current_user_pk ,user_pk, date, users_work_time):
    today = datetime.datetime.today().date()
    today_style_class = ''
    if today == date:
        today_style_class = 'border border-dark'
    results = WorkTask.objects.exclude(Q(deadline__isnull=True) | Q(status='deleted')).filter(
            Q(deadline=date) & Q(assigned_to=user_pk)
            ).order_by('assigned_to', 'deadline').\
                values('deadline', 'assigned_to', 'assigned_to__work_time').\
                    annotate(total_priority=Sum('priority'))
    
    result = results.first()

    total_priority = 0
    work_time = 8
    free_time = 8
    work_day = WorkDay.objects.filter(date=date, user__pk=user_pk)
    if work_day.exists():
        work_day = work_day.first()
        work_time = work_day.work_time
        free_time = work_day.work_time
    
    if result:
        free_time = work_time - result['total_priority']

    if free_time == int(free_time):
        free_time = int(free_time)
    
    color = ''
    if free_time == 0:
        color = 'blue'
    elif free_time < 0 :
        color = 'red'
    elif free_time <= 3:
        color = 'orange'
    elif free_time == work_time:
        color = 'green'
    
    jalali_date = date2jalali(date).strftime("%Y/%m/%d")

    if user_pk == current_user_pk:
        return mark_safe(f"""
            <td dir="ltr" class="text-dark bg-light-{color} {today_style_class}">
            <a class="text-dark font-weight-bold" href="/work/tasks/?deadline_from={jalali_date}&deadline_to={jalali_date}&my_tasks=on">
            {free_time} / {work_time}
            </a>
            </td>
            """
        )
    return mark_safe(f"""
            <td dir="ltr" class="text-dark bg-light-{color} {today_style_class}">
            {free_time} / {work_time}
            </td>
            """
        )
    


@register.simple_tag
def get_user_free_times_for_dashboard(current_user_pk, date, users_work_time):
    today = datetime.datetime.today().date()
    today_style_class = ''
    
    if today == date:
        today_style_class = 'border border-dark'

    # Corrected query with proper Q() usage and without using | operator incorrectly
    results = WorkTask.objects.exclude(
        Q(deadline__isnull=True) | Q(status='deleted')
    ).filter(
        deadline=date, assigned_to=current_user_pk
    ).order_by('assigned_to', 'deadline').values(
        'deadline', 'assigned_to', 'assigned_to__work_time'
    ).annotate(
        total_priority=Sum('priority')
    )

    result = results.first()

    total_priority = 0
    work_time = 8  # Default work time
    free_time = 8  # Default free time
    
    # Check if work day exists for the given user and date
    work_day = WorkDay.objects.filter(date=date, user__pk=current_user_pk)
    if work_day.exists():
        work_day = work_day.first()
        work_time = work_day.work_time
        free_time = work_day.work_time
    
    if result:
        free_time = work_time - result['total_priority']

    if free_time == int(free_time):
        free_time = int(free_time)

    # Determine the background color based on free time
    color = ''
    if free_time == 0:
        color = 'blue'
    elif free_time < 0:
        color = 'red'
    elif free_time <= 3:
        color = 'orange'
    elif free_time == work_time:
        color = 'green'

    # Convert the date to Jalali format
    jalali_date = date2jalali(date).strftime("%Y/%m/%d")
    weekday = get_day_name(date.weekday())

    if free_time < 0:
        free_time = f'{abs(free_time)}-'

    # Generate the HTML with proper styles and classes
    return mark_safe(f"""
        <a class="col-md col-6 border align-self-center p-2 text-center text-dark bg-light-{color} {today_style_class}"
           href="/work/tasks/?deadline_from={jalali_date}&deadline_to={jalali_date}&my_tasks=on">
            <span>{free_time}</span><br>
            <span>{weekday}</span>
            {" (امروز)" if date == today else ""}
        </a>
    """)
