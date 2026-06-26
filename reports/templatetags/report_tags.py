from django import template
register = template.Library()

@register.filter
def index(list, index):
    return list[index]['total_subtasks']


@register.filter
def get_subtask_value(subtasks, key):
    print("2", subtasks, key)
    return subtasks[key]


@register.filter
def get_user_total_priority(user_id, users_priority_list):
    users_priority = next(item for item in users_priority_list if item["id"] == user_id)
    return users_priority["total_priority"]