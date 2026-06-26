from sdo.models import Project
from django.db.models import Q
from jdatetime import datetime as jdatetime


def get_user_projects(user):
    return Project.objects.filter(Q(created_by=user) | \
                Q(invited_users=user)).distinct()


# ------------------------------- Convert jalali to gregorian date --------------------------------
def convert_to_gregorian(input_date):
    j_date = jdatetime(int(input_date.split('/')[0]), int(input_date.split('/')[1]), int(input_date.split('/')[2]))
    return j_date.togregorian().date()