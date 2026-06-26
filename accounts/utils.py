import random


def generate_new_verify_code():
    from .models import VerifyCode

    while True:
        new_code = str(random.randint(10000, 99999))  # Generate a 5-digit random code
        if not VerifyCode.objects.filter(code=new_code).exists():
            return new_code


def get_user_mood_by_number(number):
     moods_dict = {
          "5": "عالی",
          "4": "خوب",
          "3": "عادی",
          "2": "بد",
          "1": "خیلی بد",
     }
     try:
          return moods_dict[str(int(number))]
     except:
          return 'حال نامشخص'