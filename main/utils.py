from io import BytesIO
import xlsxwriter
from datetime import datetime
import jdatetime as base_jdatetime
from jdatetime import datetime as jdatetime
from datetime import datetime, timedelta
from django.http import HttpResponse
from django.db.models import *
from django.db.models import Value as V
from django.db.models.functions import Concat 
import requests
from config.settings import KAVENEGAR_API_KEY
from .models import SmsLog
from django.db import models
from persiantools.jdatetime import JalaliDateTime
from jdatetime import datetime as jdatetime
from jalali_date import datetime2jalali



class TelegramApplManager(models.Manager):
    def get_queryset(self):
        return super(TelegramApplManager, self).get_queryset().using('telegram_bot')


def get_smart_date(date):
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    if date == today:
        return 'امروز'
    elif date == yesterday:
        return 'دیروز'
    elif date == tomorrow:
        return 'فردا'
    else:
        return base_jdatetime.date.fromgregorian(date=date).strftime("%Y/%m/%d")


def get_persian_date(date):
    month = ''
    year = date.year
    day = date.day
    jdate = base_jdatetime.date.fromgregorian(date=date)
    if date.month == 1:
        month = 'فروردین'
    elif date.month == 2:
        month = 'اردیبهشت'
    elif date.month == 3:
        month = 'خرداد'
    elif date.month == 4:
        month = 'تیر'
    elif date.month == 5:
        month = 'مرداد'
    elif date.month == 6:
        month = 'شهریور'
    elif date.month == 7:
        month = 'مهر'
    elif date.month == 8:
        month = 'آبان'
    elif date.month == 9:
        month = 'آذر'
    elif date.month == 10:
        month = 'دی'
    elif date.month == 11:
        month = 'بهمن'
    elif date.month == 12:
        month = 'اسفند'
    
    return f"{day} {month} {year}"


def get_persian_month(date):
    date = base_jdatetime.date.fromgregorian(date=date)
    month = ''
    year = date.year
    if date.month == 1:
        month = 'فروردین'
    elif date.month == 2:
        month = 'اردیبهشت'
    elif date.month == 3:
        month = 'خرداد'
    elif date.month == 4:
        month = 'تیر'
    elif date.month == 5:
        month = 'مرداد'
    elif date.month == 6:
        month = 'شهریور'
    elif date.month == 7:
        month = 'مهر'
    elif date.month == 8:
        month = 'آبان'
    elif date.month == 9:
        month = 'آذر'
    elif date.month == 10:
        month = 'دی'
    elif date.month == 11:
        month = 'بهمن'
    elif date.month == 12:
        month = 'اسفند'
    
    return f"{month} {year}"


def export_excel_dashboard(queryset):
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet()
    export_data = queryset.select_related('taskid', 'taskid__todolist').\
        values_list('pk', 'title', 'description', 'priority', 'deadline', 'is_done', 'pm_status', 'admin_status',
            'assigned_to', 'assigned_to__first_name', 'assigned_to__last_name', 'assigned_to__username')
    export_field_names = ['شناسه کار', 'عنوان کار', 'توضیحات کار', 'ارزش کار',
                          'تاریخ ددلاین', 'انجام شده؟', 'وضعیت مدیر پروژه', 'وضعیت مدیریت کل',
                          'ایدی واگذاری کار', 'نام واگذاری کار', 
                          'نام خانوادگی واگذاری کار', 'نام کاربری واگذاری کار']

    today = jdatetime.now().strftime('%Y-%m-%d__%H-%M')
    table_name = f'reports__{today}'
    title_cell_format = workbook.add_format({'bold': True})
    row_num = 0
    for col_num in range(len(export_field_names)):
        worksheet.write(row_num, col_num, export_field_names[col_num], title_cell_format)

    for row in export_data:
        row_num += 1
        for col_num in range(len(row)):
            if row[col_num]:
                worksheet.write(row_num, col_num, str(row[col_num]))
    workbook.close()

    # create a response
    response = HttpResponse(content_type='application/vnd.ms-excel')

    # tell the browser what the file is named
    response['Content-Disposition'] = f'attachment;filename="{table_name}.xlsx"'

    # put the spreadsheet data into the response
    response.write(output.getvalue())

    # return the response
    return response


def export_excel(queryset):
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet()
    today_date = datetime.today().date()
    today = jdatetime.now().strftime('%Y-%m-%d__%H-%M')

    model_name = queryset.model.__name__
    print(model_name)
    
    if model_name == 'Task':
        table_name = 'TasksReport'
        data = queryset.values_list('todo_list__title', 'assigned_to',
        "full_name", "total_tasks", "completed_tasks", "incompleted_tasks", 
        "expired_tasks", "total_priority")

        field_verbose_names = ['نام پروژه' ,'آیدی کاربر', 'نام کابر',
        'تعداد کل کارها', 'تعداد کارهای انجام شده',
         'تعداد کارهای انجام نشده (مهلت دار)', 
         'تعداد کارهای معوق',
         'مجموع ارزش کارها']

    elif model_name == 'SubTask':
        table_name = 'SubTasksReport'
        data = queryset.values_list('taskid__todo_list__title', 'assigned_to',
        "full_name", "total_subtasks", "completed_subtasks", "incompleted_subtasks", 
        "expired_subtasks", "total_priority")

        field_verbose_names = ['نام پروژه', 'آیدی کاربر', 'نام کاربر',
        'تعداد کل زیرمجموعه‌ها', 'تعداد زیرمجموعه‌های انجام شده',
         'تعداد زیرمجموعه‌های انجام نشده (مهلت دار)', 
         'تعداد زیرمجموعه‌های معوق',
         'محموع ارزش زیرمجموعه‌ها']
        
    
    title_cell_format = workbook.add_format({'bold': True})
    row_num = 0
    for col_num in range(len(field_verbose_names)):
        worksheet.write(row_num, col_num, field_verbose_names[col_num], title_cell_format)

    for row in data:
        row_num += 1
        for col_num in range(len(row)):
            if row[col_num]:
                worksheet.write(row_num, col_num, str(row[col_num]))
    workbook.close()

    # create a response
    response = HttpResponse(content_type='application/vnd.ms-excel')

    # tell the browser what the file is named
    response['Content-Disposition'] = f'attachment;filename="{table_name}__{today}.xlsx"'

    # put the spreadsheet data into the response
    response.write(output.getvalue())

    # return the response
    return response


def export_label_work_tasks_excel(tasks_data, label_title):
    """Export label work tasks report to Excel"""
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet()
    
    # Persian headers
    headers = [
        'عنوان تسک',
        'تاریخ انجام',
        'کاربر اختصاص‌یافته',
        'از طرف کاربر',
        'ارزش کار'
    ]
    
    # Format for headers
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#D3D3D3',
        'border': 1,
        'align': 'center'
    })
    
    # Format for data cells
    data_format = workbook.add_format({
        'border': 1,
        'align': 'center'
    })
    
    # Write headers
    for col_num, header in enumerate(headers):
        worksheet.write(0, col_num, header, header_format)
    
    # Write data
    row_num = 1
    for task in tasks_data:
        worksheet.write(row_num, 0, task.title, data_format)
        # Handle done_at field properly - it's a property, not a method
        done_at_value = task.get_done_at
        worksheet.write(row_num, 1, str(done_at_value), data_format)
        worksheet.write(row_num, 2, str(task.assigned_to), data_format)
        worksheet.write(row_num, 3, str(task.created_by), data_format)
        worksheet.write(row_num, 4, task.priority or 0, data_format)
        row_num += 1
    
    # Auto-adjust column widths
    worksheet.set_column(0, 0, 30)  # عنوان تسک
    worksheet.set_column(1, 1, 15)  # تاریخ انجام
    worksheet.set_column(2, 2, 20)  # کاربر اختصاص‌یافته
    worksheet.set_column(3, 3, 20)  # از طرف کاربر
    worksheet.set_column(4, 4, 12)  # ارزش کار
    
    workbook.close()
    
    # Create response
    response = HttpResponse(content_type='application/vnd.ms-excel')
    today = jdatetime.now().strftime('%Y-%m-%d__%H-%M')
    filename = f'label_work_tasks_{label_title}__{today}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(output.getvalue())
    
    return response


def send_sms(data, subject, user):
    url = f"https://api.kavenegar.com/v1/{KAVENEGAR_API_KEY}/verify/lookup.json" 
    status = True
    try:
        r = requests.get(url, params=data) # Send SMS
    except Exception as e: 
        new_sms_log = SmsLog(is_sent=False)
        new_sms_log.subject = subject
        new_sms_log.user = user
        new_sms_log.status_code = 999
        new_sms_log.save()
        status = False
        return status
    else:
        if r.status_code == 200:
            new_sms_log = SmsLog(is_sent=True)
        else:
            status = False
            new_sms_log = SmsLog(is_sent=False)
        new_sms_log.status_code = r.status_code
        new_sms_log.subject = subject
        new_sms_log.user = user
        new_sms_log.description = data
        if subject == 'project_invite':
            new_sms_log.description = data['token2']
        new_sms_log.save()
        return status


def get_dict_of_model_fields(opts, exlcude_fields):
    model_fields = [field.name for field in opts.fields if field.name not in exlcude_fields]
    model_verbose_names = [field.verbose_name for field in opts.fields if field.name not in exlcude_fields]
    fields = {}
    for key in model_fields:
        for value in model_verbose_names:
            fields[key] = value
            model_verbose_names.remove(value)
            break

    return fields


def get_current_week_range():
    today = JalaliDateTime.now()  
    weekday = today.weekday() 
    saturday = today - timedelta(days=weekday)  
    friday = saturday + timedelta(days=6) 
    return saturday.to_gregorian().date(), friday.to_gregorian().date() 


def convert_to_gregorian(input_date):
    j_date = jdatetime(int(input_date.split('/')[0]), int(input_date.split('/')[1]), int(input_date.split('/')[2]))
    return j_date.togregorian().date()
