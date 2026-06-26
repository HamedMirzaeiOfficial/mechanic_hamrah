from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.utils import timezone
from django.urls import reverse
from django.db import connection
from django.db import IntegrityError
from .models import Document, DocumentAttachment, DocumentComment, Tag, DocumentSection
from accounts.mixins import ContentCreatorAccessMixin
from .forms import *
from .access import (
    get_accessible_documents_queryset,
    get_documents_org_queryset,
    get_tags_queryset,
    get_user_org,
)
from accounts.models import User
import os


# Tag Management Views
class TagListView(LoginRequiredMixin, ContentCreatorAccessMixin, ListView):
    model = Tag
    template_name = 'notion/tags/tag_list.html'
    context_object_name = 'tags'
    paginate_by = 20
    
    def get_queryset(self):
        return get_tags_queryset(self.request.user).order_by('name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        from django.db.models import Count, Q
        from datetime import datetime, timedelta
        
        tags = get_tags_queryset(self.request.user)
        documents = get_documents_org_queryset(self.request.user)
        
        total_tags = tags.count()
        total_documents = documents.count()
        tagged_documents = documents.filter(tags__isnull=False).distinct().count()
        
        popular_tags = tags.annotate(
            document_count=Count('documents')
        ).order_by('-document_count')[:5]
        
        week_ago = datetime.now() - timedelta(days=7)
        recent_tags = tags.filter(created_at__gte=week_ago).count()
        
        unused_tags = tags.filter(documents__isnull=True).count()
        
        color_distribution = tags.values('color').annotate(
            count=Count('id')
        ).order_by('-count')[:8]
        
        user_tags = tags.filter(created_by=self.request.user).count()
        user_documents = documents.filter(author=self.request.user).count()
        
        context.update({
            'total_tags': total_tags,
            'total_documents': total_documents,
            'tagged_documents': tagged_documents,
            'popular_tags': popular_tags,
            'recent_tags': recent_tags,
            'unused_tags': unused_tags,
            'color_distribution': color_distribution,
            'user_tags': user_tags,
            'user_documents': user_documents,
            'untagged_documents': total_documents - tagged_documents,
        })
        
        return context


class TagCreateView(LoginRequiredMixin, ContentCreatorAccessMixin, CreateView):
    model = Tag
    form_class = TagForm
    template_name = 'notion/tags/tag_form.html'
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.organization = get_user_org(self.request.user)
        messages.success(self.request, 'برچسب با موفقیت ایجاد شد.')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('notion:tag_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'ایجاد برچسب جدید'
        context['button_text'] = 'ایجاد برچسب'
        return context


class TagUpdateView(LoginRequiredMixin, ContentCreatorAccessMixin, UpdateView):
    model = Tag
    form_class = TagForm
    template_name = 'notion/tags/tag_form.html'

    def get_queryset(self):
        return get_tags_queryset(self.request.user)
    
    def form_valid(self, form):
        messages.success(self.request, 'برچسب با موفقیت بروزرسانی شد.')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('notion:tag_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'ویرایش برچسب'
        context['button_text'] = 'بروزرسانی برچسب'
        return context


class TagDeleteView(LoginRequiredMixin, ContentCreatorAccessMixin, DeleteView):
    model = Tag
    template_name = 'notion/tags/tag_confirm_delete.html'
    success_url = '/notion/tags/'

    def get_queryset(self):
        return get_tags_queryset(self.request.user)
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'برچسب با موفقیت حذف شد.')
        return super().delete(request, *args, **kwargs)


@login_required
def create_tag_ajax(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        color = request.POST.get('color', '#3498db')
        description = request.POST.get('description', '')
        org = get_user_org(request.user)
        
        if name:
            if not org and not request.user.is_superuser:
                return JsonResponse({
                    'success': False,
                    'error': 'سازمان کاربر مشخص نیست.',
                })
            lookup = {'name': name}
            defaults = {
                'color': color,
                'description': description,
                'created_by': request.user,
            }
            if org:
                lookup['organization'] = org
                defaults['organization'] = org
            try:
                tag, created = Tag.objects.get_or_create(**lookup, defaults=defaults)
            except IntegrityError:
                # Avoid 500 on rare unique/constraint races; try to fetch the existing tag.
                tag = Tag.objects.filter(**lookup).first()
                if not tag:
                    return JsonResponse({
                        'success': False,
                        'error': 'خطا در ایجاد برچسب. دوباره تلاش کنید.'
                    }, status=400)
            
            if created:
                return JsonResponse({
                    'success': True,
                    'tag': {
                        'id': tag.id,
                        'name': tag.name,
                        'color': tag.color,
                        'description': tag.description
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'برچسب با این نام قبلاً وجود دارد.'
                })
        else:
            return JsonResponse({
                'success': False,
                'error': 'نام برچسب الزامی است.'
            })
    
    return JsonResponse({'success': False, 'error': 'درخواست نامعتبر'})



class DocumentListView(LoginRequiredMixin, ListView):
    model = Document
    template_name = 'notion/document_list.html'
    context_object_name = 'documents'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = get_accessible_documents_queryset(self.request.user)
        
        search = self.request.GET.get('search')
        tag = self.request.GET.get('tag')
        author = self.request.GET.get('author')
        is_public = self.request.GET.get('is_public')
        
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(content__icontains=search) |
                # tags is a ManyToMany relation; filter by tag name instead of icontains on the relation itself.
                Q(tags__name__icontains=search)
            )
        
        if tag:
            queryset = queryset.filter(tags=tag)
        
        if author:
            queryset = queryset.filter(author_id=author)
        
        if is_public:
            queryset = queryset.filter(is_public=True)
        
        return queryset.order_by('-updated_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = DocumentSearchForm(self.request.GET, user=self.request.user)
        accessible_documents = get_accessible_documents_queryset(self.request.user)
        context['total_documents'] = accessible_documents.count()

        # Values used by the "board-like" filter sidebar UI.
        search_value = self.request.GET.get('search', '').strip()
        tag_value = self.request.GET.get('tag', '').strip()
        author_value = self.request.GET.get('author', '').strip()
        is_public_value = self.request.GET.get('is_public', '').strip()

        context['search'] = search_value
        context['selected_tag_id'] = tag_value
        context['selected_author_id'] = author_value
        context['is_public_only'] = bool(is_public_value)
        context['active_filters_count'] = len(
            [v for v in [search_value, tag_value, author_value, is_public_value] if v]
        )

        # Important: available tags should include tags even if they are not used
        # by any document yet (tags with 0 documents must still be selectable).
        context['available_tags'] = get_tags_queryset(self.request.user).distinct().order_by('name')
        authors_qs = User.objects.filter(
            is_active=True,
            id__in=accessible_documents.values_list('author_id', flat=True),
        )
        org = get_user_org(self.request.user)
        if org:
            authors_qs = authors_qs.filter(org=org)
        context['available_authors'] = authors_qs.order_by('username')
        context['status_choices'] = Document.STATUS_CHOICES
        return context


class DocumentDetailView(LoginRequiredMixin, DetailView):
    model = Document
    template_name = 'notion/document_detail.html'
    context_object_name = 'document'

    def get_queryset(self):
        return get_accessible_documents_queryset(self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        document = self.get_object()
        context['attachments'] = document.get_attachments()
        context['comments'] = document.comments.all()
        context['comment_form'] = DocumentCommentForm()
        context['attachment_form'] = DocumentAttachmentForm()
        
        return context


class DocumentCreateView(LoginRequiredMixin, CreateView):
    model = Document
    form_class = DocumentForm
    template_name = 'notion/document_form.html'
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.organization = get_user_org(self.request.user)
        response = super().form_valid(form)
        # Create default sections for new documents
        self.object.create_default_sections()
        messages.success(self.request, 'سند با موفقیت ایجاد شد.')
        return response
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'ایجاد سند جدید'
        context['button_text'] = 'ایجاد سند'
        context['selected_tag_ids'] = []
        return context


class DocumentUpdateView(LoginRequiredMixin, UpdateView):
    """Update view for existing documents"""
    model = Document
    form_class = DocumentForm
    template_name = 'notion/document_form.html'

    def get_queryset(self):
        return get_accessible_documents_queryset(self.request.user)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, 'سند با موفقیت بروزرسانی شد.')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'ویرایش سند'
        context['button_text'] = 'بروزرسانی سند'
        context['selected_tag_ids'] = list(self.object.tags.values_list('pk', flat=True))
        return context


class DocumentDeleteView(LoginRequiredMixin, DeleteView):
    """Delete view for documents"""
    model = Document
    template_name = 'notion/document_confirm_delete.html'
    success_url = '/notion/'

    def get_queryset(self):
        return get_accessible_documents_queryset(self.request.user)
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'سند با موفقیت حذف شد.')
        return super().delete(request, *args, **kwargs)


@login_required
def upload_attachment(request, document_id):
    """Handle file uploads for documents"""
    document = get_object_or_404(get_accessible_documents_queryset(request.user), id=document_id)
    
    if request.method == 'POST':
        form = DocumentAttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            files = request.FILES.getlist('file')
            created_attachments = []
            
            for file in files:
                # Determine file type
                file_extension = os.path.splitext(file.name)[1].lower()
                file_type = 'other'
                
                if file_extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg']:
                    file_type = 'image'
                elif file_extension in ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt']:
                    file_type = 'document'
                elif file_extension in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm', '.mkv']:
                    file_type = 'video'
                elif file_extension in ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a']:
                    file_type = 'audio'
                elif file_extension in ['.zip', '.rar', '.7z', '.tar', '.gz']:
                    file_type = 'archive'
                
                # Create attachment
                attachment = DocumentAttachment(
                    document=document,
                    file=file,
                    file_name=file.name,
                    file_type=file_type,
                    file_size=file.size,
                    description=form.cleaned_data.get('description', '')
                )
                attachment.save()
                created_attachments.append(attachment)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                attachments_qs = DocumentAttachment.objects.filter(document_id=document_id).order_by('-uploaded_at')
                attachments_count = attachments_qs.count()

                attachments_payload = []
                for att in created_attachments:
                    attachments_payload.append({
                        'id': att.id,
                        'file_url': att.file.url,
                        'file_name': att.file_name,
                        'file_size_display': att.get_file_size_display(),
                        'description': att.description[:200] if att.description else '',
                        'file_type': att.file_type,
                        'is_image': att.is_image(),
                        'can_delete': True if att.document.author_id == request.user.id else False,
                        'delete_url': reverse('notion:delete_attachment', args=[att.id]),
                    })

                return JsonResponse({
                    'success': True,
                    'attachments': attachments_payload,
                    'attachments_count': attachments_count,
                })

            messages.success(request, f'{len(files)} فایل با موفقیت آپلود شد.')
            return redirect('notion:document_detail', pk=document_id)
        elif request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # AJAX: send validation errors instead of redirecting.
            return JsonResponse({
                'success': False,
                'error': 'خطا در آپلود فایل.',
                'errors': {field: [str(e) for e in errs] for field, errs in form.errors.items()},
            }, status=400)
    
    return redirect('notion:document_detail', pk=document_id)


@login_required
def delete_attachment(request, attachment_id):
    """Delete a file attachment"""
    attachment = get_object_or_404(
        DocumentAttachment.objects.filter(document__in=get_accessible_documents_queryset(request.user)),
        id=attachment_id
    )
    document_id = attachment.document.id

    # Basic permission guard.
    if not request.user.is_superuser and attachment.document.author_id != request.user.id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'شما مجاز به حذف این پیوست نیستید.'}, status=403)
        messages.error(request, 'شما مجاز به حذف این پیوست نیستید.')
        return redirect('notion:document_detail', pk=document_id)
    
    # Delete the file from filesystem
    if attachment.file and os.path.isfile(attachment.file.path):
        os.remove(attachment.file.path)
    
    attachment.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        remaining_count = DocumentAttachment.objects.filter(document_id=document_id).count()
        return JsonResponse({'success': True, 'attachments_count': remaining_count})

    messages.success(request, 'فایل با موفقیت حذف شد.')
    return redirect('notion:document_detail', pk=document_id)


@login_required
def update_document_content_ajax(request, document_id):
    """
    AJAX endpoint to update Document.content inline.
    Expects POST: content (HTML string)
    """
    document = get_object_or_404(get_accessible_documents_queryset(request.user), id=document_id)

    if not request.user.is_superuser and document.author_id != request.user.id:
        return JsonResponse({'success': False, 'error': 'شما مجاز به ویرایش این سند نیستید.'}, status=403)

    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'درخواست نامعتبر'}, status=400)

    content = request.POST.get('content', '')

    # If placeholder was never replaced, ensure it doesn't get persisted.
    if 'placeholder-text' in content:
        content = ''

    document.content = content
    document.save(update_fields=['content'])
    return JsonResponse({'success': True})


@login_required
def add_comment(request, document_id):
    """Add a comment to a document"""
    document = get_object_or_404(get_accessible_documents_queryset(request.user), id=document_id)
    
    if request.method == 'POST':
        form = DocumentCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.document = document
            comment.author = request.user
            comment.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                # Keep client-side rendering simple; avoid full page reload.
                created_display = comment.created_at.strftime('%Y/%m/%d %H:%M')
                return JsonResponse({
                    'success': True,
                    'comment': {
                        'id': comment.id,
                        'author_name': comment.author.get_full_name() or comment.author.username,
                        'created_at_display': created_display,
                        'content': comment.content,
                        'can_delete': True,  # author can always delete
                        'delete_url': reverse('notion:delete_comment', args=[comment.id]),
                    },
                    'comments_count': document.comments.count(),
                })

            messages.success(request, 'نظر با موفقیت اضافه شد.')
        elif request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # AJAX: send validation errors instead of redirecting.
            return JsonResponse({
                'success': False,
                'error': 'خطا در ارسال نظر.',
                'errors': {field: [str(e) for e in errs] for field, errs in form.errors.items()},
            }, status=400)
    
    return redirect('notion:document_detail', pk=document_id)


@login_required
def delete_comment(request, comment_id):
    """Delete a comment"""
    comment = get_object_or_404(
        DocumentComment.objects.filter(document__in=get_accessible_documents_queryset(request.user)),
        id=comment_id
    )
    document_id = comment.document.id
    
    # Only allow author or document owner to delete
    if request.user.is_superuser or comment.author == request.user or comment.document.author == request.user:
        # DB schema contains a self-referential FK via `parent_id` (not present in current model),
        # so we must delete children first to avoid FK constraint errors.
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM notion_documentcomment WHERE parent_id = %s",
                    [comment_id],
                )
        except Exception:
            # If the column doesn't exist for some environments, fall back to normal delete.
            # The original error will surface then, helping diagnose.
            pass

        comment.delete()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # If deleted via AJAX, return JSON so the UI can update without reload.
            # Re-fetch count after delete.
            remaining_count = Document.objects.get(id=document_id).comments.count()
            return JsonResponse({
                'success': True,
                'comments_count': remaining_count,
            })

        messages.success(request, 'نظر با موفقیت حذف شد.')
    else:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': 'شما مجاز به حذف این نظر نیستید.'}, status=403)
        messages.error(request, 'شما مجاز به حذف این نظر نیستید.')
    
    return redirect('notion:document_detail', pk=document_id)


def download_attachment(request, attachment_id):
    """Download a file attachment"""
    attachment = get_object_or_404(
        DocumentAttachment.objects.filter(document__in=get_accessible_documents_queryset(request.user)),
        id=attachment_id
    )
    
    response = JsonResponse({
        'download_url': attachment.file.url,
        'filename': attachment.file_name
    })
    return response


# Document Section Views
class DocumentSectionCreateView(LoginRequiredMixin, CreateView):
    model = DocumentSection
    form_class = DocumentSectionForm
    template_name = 'notion/section_form.html'
    
    def form_valid(self, form):
        document_id = self.kwargs.get('document_id')
        document = get_object_or_404(get_accessible_documents_queryset(self.request.user), id=document_id)
        form.instance.document = document
        messages.success(self.request, 'بخش با موفقیت ایجاد شد.')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        document_id = self.kwargs.get('document_id')
        context['document'] = get_object_or_404(get_accessible_documents_queryset(self.request.user), id=document_id)
        context['title'] = 'ایجاد بخش جدید'
        context['button_text'] = 'ایجاد بخش'
        return context
    
    def get_success_url(self):
        return reverse('notion:document_detail', kwargs={'pk': self.object.document.id})


class DocumentSectionUpdateView(LoginRequiredMixin, UpdateView):
    """Update view for existing document sections"""
    model = DocumentSection
    form_class = DocumentSectionForm
    template_name = 'notion/section_form.html'

    def get_queryset(self):
        return DocumentSection.objects.filter(document__in=get_accessible_documents_queryset(self.request.user))
    
    def form_valid(self, form):
        messages.success(self.request, 'بخش با موفقیت بروزرسانی شد.')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['document'] = self.object.document
        context['title'] = 'ویرایش بخش'
        context['button_text'] = 'بروزرسانی بخش'
        return context
    
    def get_success_url(self):
        return reverse('notion:document_detail', kwargs={'pk': self.object.document.id})


class DocumentSectionDeleteView(LoginRequiredMixin, DeleteView):
    """Delete view for document sections"""
    model = DocumentSection
    template_name = 'notion/section_confirm_delete.html'

    def get_queryset(self):
        return DocumentSection.objects.filter(document__in=get_accessible_documents_queryset(self.request.user))
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'بخش با موفقیت حذف شد.')
        return super().delete(request, *args, **kwargs)
    
    def get_success_url(self):
        return reverse('notion:document_detail', kwargs={'pk': self.object.document.id})


@login_required
def add_section_ajax(request, document_id):
    """AJAX view for adding new sections"""
    if request.method == 'POST':
        document = get_object_or_404(get_accessible_documents_queryset(request.user), id=document_id)
        section_type = request.POST.get('section_type', 'custom')
        title = request.POST.get('title', '')
        
        if title:
            # Get the next order number
            last_section = document.sections.order_by('-order').first()
            next_order = (last_section.order + 1) if last_section else 0
            
            section = DocumentSection.objects.create(
                document=document,
                title=title,
                section_type=section_type,
                order=next_order,
                content=DocumentSection().get_default_content()
            )
            
            return JsonResponse({
                'success': True,
                'section': {
                    'id': section.id,
                    'title': section.title,
                    'section_type': section.section_type,
                    'content': section.content,
                    'order': section.order,
                }
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'عنوان بخش الزامی است.'
            })
    
    return JsonResponse({'success': False, 'error': 'درخواست نامعتبر'})


@login_required
def update_section_ajax(request, section_id):
    """AJAX view for updating section content inline"""
    if request.method == 'POST':
        section = get_object_or_404(
            DocumentSection.objects.filter(document__in=get_accessible_documents_queryset(request.user)),
            id=section_id
        )
        
        # Check if user has permission to edit
        if not request.user.is_superuser and section.document.author != request.user:
            return JsonResponse({'success': False, 'error': 'شما مجاز به ویرایش این سند نیستید.'})
        
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        
        if title:
            section.title = title
            section.content = content
            section.save()
            
            return JsonResponse({
                'success': True,
                'message': 'بخش با موفقیت بروزرسانی شد.',
                'section': {
                    'id': section.id,
                    'title': section.title,
                    'content': section.content
                }
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'عنوان بخش الزامی است.'
            })
    
    return JsonResponse({'success': False, 'error': 'درخواست نامعتبر'})


@login_required
def delete_section_ajax(request, section_id):
    """AJAX view for deleting sections"""
    if request.method == 'POST':
        section = get_object_or_404(
            DocumentSection.objects.filter(document__in=get_accessible_documents_queryset(request.user)),
            id=section_id
        )
        
        # Check if user has permission to edit
        if not request.user.is_superuser and section.document.author != request.user:
            return JsonResponse({'success': False, 'error': 'شما مجاز به ویرایش این سند نیستید.'})
        
        section.delete()
        return JsonResponse({
            'success': True,
            'message': 'بخش با موفقیت حذف شد.'
        })
    
    return JsonResponse({'success': False, 'error': 'درخواست نامعتبر'})


# ---------------------------------------------------------------------------
# Quick CRUD (AJAX)
# ---------------------------------------------------------------------------
def _json_errors_from_form(form):
    """Convert Django form errors to JSON-serializable structure."""
    return {field: [str(e) for e in errs] for field, errs in form.errors.items()}


class DocumentQuickCreateAjaxView(LoginRequiredMixin, View):
    """Create document from the list modal without CKEditor."""

    def post(self, request):
        form = DocumentQuickCreateForm(request.POST, user=request.user)
        if not form.is_valid():
            return JsonResponse({'success': False, 'errors': _json_errors_from_form(form)}, status=400)

        title = form.cleaned_data['title'].strip()
        status = form.cleaned_data.get('status') or 'draft'
        is_public = bool(form.cleaned_data.get('is_public', False))
        tag_ids = list(form.cleaned_data.get('tags') or [])

        org = get_user_org(request.user)
        if not org and not request.user.is_superuser:
            return JsonResponse({'success': False, 'error': 'سازمان کاربر مشخص نیست.'}, status=400)

        allowed_tag_ids = set(get_tags_queryset(request.user).filter(pk__in=[t.id for t in tag_ids]).values_list('pk', flat=True))
        document = Document.objects.create(
            author=request.user,
            organization=org,
            title=title,
            status=status,
            is_public=is_public,
            content='',
        )
        document.tags.set(list(allowed_tag_ids))
        document.create_default_sections()

        return JsonResponse({'success': True})


class DocumentQuickUpdateAjaxView(LoginRequiredMixin, View):
    """Update document from the list modal without CKEditor."""

    def post(self, request, pk):
        document = get_object_or_404(get_accessible_documents_queryset(request.user), id=pk)
        if not request.user.is_superuser and document.author_id != request.user.id:
            return JsonResponse({'success': False, 'error': 'شما مجاز به ویرایش این سند نیستید.'}, status=403)

        form = DocumentQuickUpdateForm(request.POST, user=request.user)
        if not form.is_valid():
            return JsonResponse({'success': False, 'errors': _json_errors_from_form(form)}, status=400)

        # Ensure the hidden document_id is consistent with URL pk.
        posted_doc_id = form.cleaned_data.get('document_id')
        if int(posted_doc_id) != int(pk):
            return JsonResponse({'success': False, 'error': 'شناسه سند نامعتبر است.'}, status=400)

        document.title = form.cleaned_data['title'].strip()
        document.status = form.cleaned_data.get('status') or document.status or 'draft'
        document.is_public = bool(form.cleaned_data.get('is_public', False))

        tag_ids = list(form.cleaned_data.get('tags') or [])
        document.save(update_fields=['title', 'status', 'is_public'])
        allowed_tag_ids = get_tags_queryset(request.user).filter(
            pk__in=[t.id for t in tag_ids]
        ).values_list('pk', flat=True)
        document.tags.set(list(allowed_tag_ids))

        return JsonResponse({'success': True})


class DocumentQuickDeleteAjaxView(LoginRequiredMixin, View):
    """Delete document from the list modal."""

    def post(self, request, pk):
        document = get_object_or_404(get_accessible_documents_queryset(request.user), id=pk)
        if not request.user.is_superuser and document.author_id != request.user.id:
            return JsonResponse({'success': False, 'error': 'شما مجاز به حذف این سند نیستید.'}, status=403)

        document.delete()
        return JsonResponse({'success': True})
