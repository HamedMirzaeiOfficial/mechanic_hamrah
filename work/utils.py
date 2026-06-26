from jalali_date import datetime2jalali, date2jalali
from datetime import *

def get_changed_fields(historical_record1, historical_record2):
    changed_fields = []
    for field in historical_record1._meta.fields:
        if field.name not in ['updated_at', 'history_id', 'history_date', 'history_type']:
            field_name = field.name
            value1 = getattr(historical_record1, field_name)
            value2 = getattr(historical_record2, field_name)
            if value1 != value2:
                changed_fields.append(field_name)
    return changed_fields



def get_shamsi_month_name(value):
    if value == 1:
        return 'فروردین'
    elif value == 2:
        return 'اردیبهشت'
    elif value == 3:
        return 'خرداد'
    elif value == 4:
        return 'تیر'
    elif value == 5:
        return 'مرداد'
    elif value == 6:
        return 'شهریور'
    elif value == 7:
        return 'مهر'
    elif value == 8:
        return 'آبان'
    elif value == 9:
        return 'آذر'
    elif value == 10:
        return 'دی'
    elif value == 11:
        return 'بهمن'
    elif value == 12:
        return 'اسفند'


def get_shamsi_date(value):
    date = date2jalali(value)
    today = datetime.now().date()
    if value == today:
        return 'امروز'
    day = date.day
    month = get_shamsi_month_name(date.month)
    year = date.year
    return f'{day} {month} {year}'


def get_day_name(value):
    return days[value.weekday()]


months = {
    1: "فروردین",
    2: "اردیبهشت",
    3: "خرداد",
    4: "تیر",
    5: "مرداد",
    6: "شهریور",
    7: "مهر",
    8: "آبان",
    9: "آذر",
    10: "دی",
    11: "بهمن",
    12: "اسفند",
}

days = {
    5: "شنبه",
    6: "یکشنبه",
    0: "دوشنبه",
    1: "سه شنبه",
    2: "چهارشنبه",
    3: "پنجشنبه",
    4: "جمعه",
}