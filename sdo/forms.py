from django import forms, ModelForm
from .models import Task


class TaskUpdateForm(ModelForm):
    class Meta:
        model = Task
        fields = '__all__'