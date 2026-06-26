from django import forms
from .models import *
import jdatetime
from main.utils import convert_to_gregorian


class AttachmentFileForm(forms.ModelForm):
    class Meta:
        model = AttachmentFile
        fields = '__all__'


class ImportCustomersForm(forms.Form):
    imported_file = forms.FileField(label='',\
        widget=forms.FileInput(attrs={'accept': ".csv", 'class': "custom-file-input",'id': 'inputGroupFile01'}))


class ProductCategoryForm(forms.ModelForm):
    class Meta:
        model = ProductCategory
        exclude = ('org',)


class LineForm(forms.ModelForm):
    class Meta:
        model = Line
        exclude = ('org',)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        exclude = ('org',)

    def __init__(self, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update(autofocus = 'autofocus')


class LeadStatusForm(forms.ModelForm):
    class Meta:
        model = Lead
        fields = ('status',)


class ActivityForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ('lead', 'assigned_to', 'date', 'description')
    