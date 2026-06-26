from re import match
from django.core.exceptions import ValidationError


def phone_number_validator(value):
    if not bool(match(pattern=r"^09\d{9}$", string=value)):
        raise ValidationError(message="شماره تلفن معتبر نمیباشد.")


def national_id_validator(value):
    """
    Validates an Iranian national ID (کد ملی) using the checksum algorithm.
    Raises ValidationError with a Persian message on failure.
    """
    if not value.isdigit() or len(value) != 10:
        raise ValidationError("کد ملی باید ۱۰ رقم عددی باشد.")
    if len(set(value)) == 1:
        raise ValidationError("کد ملی وارد شده معتبر نیست.")
    check = int(value[9])
    s = sum(int(value[i]) * (10 - i) for i in range(9)) % 11
    if (s < 2 and check == s) or (s >= 2 and check == 11 - s):
        return value
    raise ValidationError("کد ملی وارد شده معتبر نیست.")


# Alias for use as a Django field validator
validate_national_id = national_id_validator