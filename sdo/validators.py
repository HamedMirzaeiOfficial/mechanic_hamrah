from django.core.exceptions import ValidationError
import re


def title_validator(value):
    if value.isdigit():
        raise ValidationError(message="عنوان نمیتواند فقط عدد باشد.")


def limit_file_size(value):
    if value.size > 41943040:
        raise ValidationError("حجم فایل نمی‌تواند بیشتر از 10 مگابایت باشد.")