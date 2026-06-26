from django import forms
from accounts.models import User
from .models import Document, DocumentAttachment, DocumentComment, Tag, DocumentSection
from django_ckeditor_5.widgets import CKEditor5Widget


class DocumentForm(forms.ModelForm):
    """Form for creating and editing documents"""
    
    class Meta:
        model = Document
        fields = ['title', 'content', 'status', 'is_public', 'tags']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'عنوان سند را وارد کنید...'
            }),
            'content': CKEditor5Widget(
                attrs={'class': 'form-control'},
                config_name='notion'
            ),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'tags': forms.CheckboxSelectMultiple(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'title': 'عنوان سند',
            'content': 'محتوای سند',
            'status': 'وضعیت',
            'is_public': 'عمومی',
            'tags': 'برچسب‌ها',
        }
    
    def __init__(self, *args, user=None, **kwargs):
        self._user = user
        super().__init__(*args, **kwargs)
        self.fields['content'].required = False
        if user is not None:
            from .access import get_tags_queryset
            self.fields['tags'].queryset = get_tags_queryset(user)
        else:
            self.fields['tags'].queryset = Tag.objects.none()


class TagForm(forms.ModelForm):
    """Form for creating and editing tags"""
    
    class Meta:
        model = Tag
        fields = ['name', 'color', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'نام برچسب را وارد کنید...'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'توضیحات اختیاری...'
            }),
        }
        labels = {
            'name': 'نام برچسب',
            'color': 'رنگ',
            'description': 'توضیحات',
        }


class DocumentSectionForm(forms.ModelForm):
    """Form for creating and editing document sections"""
    
    class Meta:
        model = DocumentSection
        fields = ['title', 'content', 'section_type', 'is_required']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'عنوان بخش را وارد کنید...'
            }),
            'content': CKEditor5Widget(
                attrs={'class': 'form-control'},
                config_name='notion'
            ),
            'section_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'is_required': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'title': 'عنوان بخش',
            'content': 'محتوای بخش',
            'section_type': 'نوع بخش',
            'is_required': 'الزامی',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].required = False


class DocumentAttachmentForm(forms.ModelForm):
    """Form for uploading file attachments"""
    
    class Meta:
        model = DocumentAttachment
        fields = ['file', 'description']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '*/*',
                'multiple': True
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'توضیحات اختیاری برای فایل...'
            }),
        }
        labels = {
            'file': 'فایل‌ها',
            'description': 'توضیحات',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].required = True


class DocumentCommentForm(forms.ModelForm):
    """Form for adding comments to documents"""
    
    class Meta:
        model = DocumentComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'نظر خود را بنویسید...'
            }),
        }
        labels = {
            'content': 'نظر',
        }


class DocumentSearchForm(forms.Form):
    """Form for searching documents"""

    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'جستجو در اسناد...'
        }),
        label='جستجو'
    )
    
    tag = forms.ModelChoiceField(
        queryset=Tag.objects.all(),
        required=False,
        empty_label='همه برچسب‌ها',
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        label='برچسب'
    )
    
    author = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label='همه نویسندگان',
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        label='نویسنده'
    )
    
    is_public = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='فقط عمومی'
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            from .access import get_tags_queryset
            self.fields['tag'].queryset = get_tags_queryset(user)
        else:
            self.fields['tag'].queryset = Tag.objects.none()


class DocumentQuickCreateForm(forms.Form):
    """Quick-create form used inside the document list modal (no CKEditor)."""

    title = forms.CharField(max_length=200, required=True)
    status = forms.ChoiceField(choices=Document.STATUS_CHOICES, required=False)
    is_public = forms.BooleanField(required=False)
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        required=False,
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].initial = 'draft'
        if user is not None:
            from .access import get_tags_queryset
            self.fields['tags'].queryset = get_tags_queryset(user)
        else:
            self.fields['tags'].queryset = Tag.objects.none()


class DocumentQuickUpdateForm(forms.Form):
    """Quick-update form used inside the document list modal (no CKEditor)."""

    document_id = forms.IntegerField(required=True)
    title = forms.CharField(max_length=200, required=True)
    status = forms.ChoiceField(choices=Document.STATUS_CHOICES, required=False)
    is_public = forms.BooleanField(required=False)
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        required=False,
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].initial = 'draft'
        if user is not None:
            from .access import get_tags_queryset
            self.fields['tags'].queryset = get_tags_queryset(user)
        else:
            self.fields['tags'].queryset = Tag.objects.none()
