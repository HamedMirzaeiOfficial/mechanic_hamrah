from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
import os
from main.models import General


def get_upload_path(instance, filename):
    """Generate upload path for files"""
    return f'notion/documents/{instance.document.id}/{filename}'


class Tag(General):
    organization = models.ForeignKey('accounts.Organization', verbose_name='سازمان مربوطه', related_name='notion_tags', on_delete=models.CASCADE, null=True)
    name = models.CharField(max_length=50, verbose_name='نام برچسب')
    slug = models.SlugField(max_length=50, blank=True, verbose_name='اسلاگ')
    color = models.CharField(max_length=7, default='#3498db', verbose_name='رنگ')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='ایجادکننده')
    
    class Meta:
        verbose_name = 'برچسب'
        verbose_name_plural = 'برچسب‌ها'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['organization', 'name'], name='notion_tag_org_name_unique'),
            models.UniqueConstraint(fields=['organization', 'slug'], name='notion_tag_org_slug_unique'),
        ]
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        # Keep slug unique within the same organization.
        # If slug is missing, generate from name. If slug already exists, ensure no collision.
        base_slug = None
        if not self.slug:
            base_slug = slugify(self.name or '')
            if not base_slug:
                base_slug = f"tag-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        else:
            base_slug = self.slug

        if self.organization and base_slug:
            slug_candidate = base_slug
            i = 1
            while Tag.objects.filter(organization=self.organization, slug=slug_candidate).exclude(pk=self.pk).exists():
                i += 1
                slug_candidate = f"{base_slug}-{i}"
            self.slug = slug_candidate
        super().save(*args, **kwargs)
    
    def get_documents_count(self):
        """Get number of documents using this tag"""
        return self.documents.count()


class Document(General):
    """Main document model similar to Notion pages"""
    STATUS_CHOICES = [
        ('draft', 'پیش‌نویس'),
        ('in_review', 'در حال بررسی'),
        ('published', 'منتشر شده'),
        ('archived', 'آرشیو شده'),
    ]

    organization = models.ForeignKey('accounts.Organization', verbose_name='سازمان مربوطه', related_name='notion_documents', on_delete=models.CASCADE, null=True)
    title = models.CharField(max_length=200, verbose_name='عنوان')
    content = models.TextField(verbose_name='محتوای اصلی', blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='نویسنده')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='وضعیت')
    is_public = models.BooleanField(default=False, verbose_name='عمومی')
    tags = models.ManyToManyField(Tag, blank=True, related_name='documents', verbose_name='برچسب‌ها')
    
    class Meta:
        verbose_name = 'سند'
        verbose_name_plural = 'اسناد'
        ordering = ['-updated_at']
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('notion:document_detail', kwargs={'pk': self.pk})
    
    def get_attachments(self):
        """Get all attachments for this document"""
        return self.attachments.all()
    
    def get_tags_list(self):
        """Get tags as a list"""
        return list(self.tags.all())
    
    def create_default_sections(self):
        """Create default sections for new documents"""
        default_sections = [
            ('overview', 'بررسی اجمالی', True),
            ('technical_details', 'جزئیات فنی', True),
            ('performance', 'ملاحظات عملکرد', False),
            ('testing', 'استراتژی تست', False),
            ('dependencies', 'وابستگی‌ها و الزامات', False),
        ]
        
        for order, (section_type, title, is_required) in enumerate(default_sections):
            DocumentSection.objects.create(
                document=self,
                title=title,
                section_type=section_type,
                order=order,
                is_required=is_required,
                content=DocumentSection().get_default_content()
            )


class DocumentSection(General):
    """Model for document sections with default templates"""
    SECTION_TYPES = [
        ('overview', 'بررسی اجمالی'),
        ('technical_details', 'جزئیات فنی'),
        ('performance', 'ملاحظات عملکرد'),
        ('testing', 'استراتژی تست'),
        ('dependencies', 'وابستگی‌ها و الزامات'),
        ('implementation', 'پیاده‌سازی'),
        ('deployment', 'استقرار'),
        ('monitoring', 'نظارت'),
        ('custom', 'سفارشی'),
    ]
    
    document = models.ForeignKey(Document, related_name='sections', on_delete=models.CASCADE, verbose_name='سند')
    title = models.CharField(max_length=200, verbose_name='عنوان بخش')
    content = models.TextField(blank=True, verbose_name='محتوای بخش')
    section_type = models.CharField(max_length=20, choices=SECTION_TYPES, default='custom', verbose_name='نوع بخش')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')
    is_required = models.BooleanField(default=False, verbose_name='الزامی')
    
    class Meta:
        verbose_name = 'بخش سند'
        verbose_name_plural = 'بخش‌های سند'
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f"{self.document.title} - {self.title}"
    
    def get_default_content(self):
        """Get default content based on section type"""
        defaults = {
            'overview': 'توضیح کلی از پیاده‌سازی فنی، تصمیمات معماری و اجزای کلیدی.',
            'technical_details': 'توضیح دقیق پیاده‌سازی، شامل APIها، مدل‌های داده، الگوریتم‌ها و تعاملات سیستم.',
            'performance': 'تحلیل پیامدهای عملکرد، نگرانی‌های مقیاس‌پذیری و استراتژی‌های بهینه‌سازی.',
            'testing': 'طرح کلی تست‌های واحد، تست‌های یکپارچگی و رویکردهای تست برای اطمینان از قابلیت اطمینان.',
            'dependencies': 'فهرست وابستگی‌های فنی، الزامات سیستم و هر سرویس خارجی مورد نیاز.',
            'implementation': 'مراحل پیاده‌سازی، نکات مهم و چالش‌های احتمالی.',
            'deployment': 'راهنمای استقرار، تنظیمات محیط و فرآیندهای انتشار.',
            'monitoring': 'استراتژی نظارت، آمارگیری و هشدارها.',
        }
        return defaults.get(self.section_type, '')


class DocumentAttachment(models.Model):
    """File attachments for documents"""
    FILE_TYPES = [
        ('image', 'تصویر'),
        ('document', 'سند'),
        ('video', 'ویدیو'),
        ('audio', 'صدا'),
        ('archive', 'آرشیو'),
        ('other', 'سایر'),
    ]
    
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='attachments', verbose_name='سند')
    file = models.FileField(upload_to=get_upload_path, verbose_name='فایل')
    file_name = models.CharField(max_length=255, verbose_name='نام فایل')
    file_type = models.CharField(max_length=20, choices=FILE_TYPES, verbose_name='نوع فایل')
    file_size = models.BigIntegerField(verbose_name='اندازه فایل (بایت)')
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ آپلود')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    
    class Meta:
        verbose_name = 'پیوست سند'
        verbose_name_plural = 'پیوست‌های اسناد'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.file_name} - {self.document.title}"
    
    def get_file_extension(self):
        """Get file extension"""
        return os.path.splitext(self.file_name)[1].lower()
    
    def is_image(self):
        """Check if file is an image"""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg']
        return self.get_file_extension() in image_extensions
    
    def is_document(self):
        """Check if file is a document"""
        doc_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt']
        return self.get_file_extension() in doc_extensions
    
    def is_video(self):
        """Check if file is a video"""
        video_extensions = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm', '.mkv']
        return self.get_file_extension() in video_extensions
    
    def is_audio(self):
        """Check if file is an audio file"""
        audio_extensions = ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a']
        return self.get_file_extension() in audio_extensions
    
    def get_file_size_display(self):
        """Get human readable file size"""
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"


class DocumentComment(General):
    """Comments on documents"""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='comments', verbose_name='سند')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='نویسنده')
    is_resolved = models.BooleanField(default=False, verbose_name='حل شده')
    content = models.TextField(verbose_name='متن نظر')
    
    class Meta:
        verbose_name = 'نظر سند'
        verbose_name_plural = 'نظرات اسناد'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"نظر {self.author.username} روی {self.document.title}"