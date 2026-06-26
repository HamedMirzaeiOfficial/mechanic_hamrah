from django.contrib import admin
from .models import Document, DocumentAttachment, DocumentComment, Tag, DocumentSection


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'color', 'created_by', 'created_at', 'documents_count']
    list_filter = ['created_at', 'created_by']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'slug']
    
    def documents_count(self, obj):
        return obj.get_documents_count()
    documents_count.short_description = 'تعداد اسناد'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'status', 'created_at', 'updated_at', 'is_public']
    list_filter = ['status', 'is_public', 'created_at', 'updated_at', 'author']
    search_fields = ['title', 'content']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['tags']


@admin.register(DocumentSection)
class DocumentSectionAdmin(admin.ModelAdmin):
    list_display = ['document', 'title', 'section_type', 'order', 'is_required', 'updated_at']
    list_filter = ['section_type', 'is_required', 'created_at']
    search_fields = ['title', 'content', 'document__title']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DocumentAttachment)
class DocumentAttachmentAdmin(admin.ModelAdmin):
    list_display = ['file_name', 'document', 'file_type', 'file_size', 'uploaded_at']
    list_filter = ['file_type', 'uploaded_at', 'document']
    search_fields = ['file_name', 'document__title', 'description']
    readonly_fields = ['file_size', 'uploaded_at']
    
    def get_file_size_display(self, obj):
        return obj.get_file_size_display()
    get_file_size_display.short_description = 'اندازه فایل'


@admin.register(DocumentComment)
class DocumentCommentAdmin(admin.ModelAdmin):
    list_display = ['document', 'author', 'created_at', 'content_preview']
    list_filter = ['created_at', 'author', 'document']
    search_fields = ['content', 'document__title', 'author__username']
    readonly_fields = ['created_at', 'updated_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'پیش‌نمایش نظر'