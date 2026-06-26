from django.urls import path
from . import views

app_name = 'notion'

urlpatterns = [
    # Tag URLs
    path('tags/', views.TagListView.as_view(), name='tag_list'),
    path('tags/create/', views.TagCreateView.as_view(), name='tag_create'),
    path('tags/<int:pk>/edit/', views.TagUpdateView.as_view(), name='tag_update'),
    path('tags/<int:pk>/delete/', views.TagDeleteView.as_view(), name='tag_delete'),
    path('tags/create-ajax/', views.create_tag_ajax, name='create_tag_ajax'),

    # Document URLs
    path('', views.DocumentListView.as_view(), name='document_list'),
    path('<int:pk>/', views.DocumentDetailView.as_view(), name='document_detail'),
    
    # Attachment URLs
    path('<int:document_id>/upload/', views.upload_attachment, name='upload_attachment'),
    path('attachment/<int:attachment_id>/delete/', views.delete_attachment, name='delete_attachment'),
    path('attachment/<int:attachment_id>/download/', views.download_attachment, name='download_attachment'),
    
    # Comment URLs
    path('<int:document_id>/comment/', views.add_comment, name='add_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    
 
    # Section URLs
    path('<int:document_id>/sections/create/', views.DocumentSectionCreateView.as_view(), name='section_create'),
    path('sections/<int:pk>/edit/', views.DocumentSectionUpdateView.as_view(), name='section_update'),
    path('sections/<int:pk>/delete/', views.DocumentSectionDeleteView.as_view(), name='section_delete'),
    path('<int:document_id>/sections/add-ajax/', views.add_section_ajax, name='add_section_ajax'),
    path('sections/<int:section_id>/update-ajax/', views.update_section_ajax, name='update_section_ajax'),
    path('sections/<int:section_id>/delete-ajax/', views.delete_section_ajax, name='delete_section_ajax'),

    # Quick CRUD AJAX
    path('ajax/documents/create/', views.DocumentQuickCreateAjaxView.as_view(), name='document_quick_create_ajax'),
    path('ajax/documents/<int:pk>/update/', views.DocumentQuickUpdateAjaxView.as_view(), name='document_quick_update_ajax'),
    path('ajax/documents/<int:pk>/delete/', views.DocumentQuickDeleteAjaxView.as_view(), name='document_quick_delete_ajax'),

    # Document content inline editing (no reload)
    path('documents/<int:document_id>/content/update-ajax/', views.update_document_content_ajax, name='update_document_content_ajax'),
]
