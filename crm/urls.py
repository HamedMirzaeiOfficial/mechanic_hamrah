from django.urls import path
from .views import *

app_name = 'crm'

urlpatterns = [

    # ------------ Lines ------------
    path('lines/', LineView.as_view(), name='lines'),
    path('lines/add/', LineCreateView.as_view(), name='add-line'),
    path('lines/<int:pk>/update/', LineUpdateView.as_view(), name='update-line'),
    path('lines/<int:pk>/delete/',LineDeleteView.as_view(), name='delete-line'),


    # ------------ Products ------------
    path('products/', ProductView.as_view(), name='products'),
    path('products/add/', ProductCreateView.as_view(), name='add-product'),
    path('products/<int:pk>/update/', ProductUpdateView.as_view(), name='update-product'),
    path('products/<int:pk>/delete/', ProductDeleteView.as_view(), name='delete-product'),


    # ------------ Leads ------------
    path('leads/', LeadView.as_view(), name='leads'),
    path('leads/add/', LeadCreateView.as_view(), name='add-lead'),
    path('leads/<int:pk>/update/', LeadUpdateView.as_view(), name='update-lead'),
    path('leads/<int:pk>/delete/', LeadDeleteView.as_view(), name='delete-lead'),
    path('leads/<int:pk>/', LeadDetailView.as_view(), name='lead-activities'),
    path('leads/<int:pk>/status/', LeadStatusUpdateView.as_view(), name='lead-status-update'),


    # ------------ Activity ------------
    path('activities/add/', ActivityCreateView.as_view(), name='add-activity'),
    path('activities/<int:pk>/update/', ActivityUpdateView.as_view(), name='update-activity'),
    path('activities/<int:pk>/delete/', ActivityDeleteView.as_view(), name='delete-activity'),


    # ------------ AttachmentFile ------------
    path('attachment_files/upload/', AttachmentFileUploadView.as_view(), name='upload-files'),





    # ------------ Product Categories ------------
    path('products/categories/', ProductCategoryView.as_view(), name='products-categories'),
    path('products/categories/add/', ProductCategoryCreateView.as_view(), \
        name='products-categories-add'),
    path('products/categories/<int:pk>/update/', ProductCategoryUpdateView.as_view(), \
        name='products-categories-update'),
    path('products/categories/<int:pk>/delete/', ProductCategoryDeleteView.as_view(), \
        name='products-categories-delete'),

    # ------------ Customers ------------
    path('customers/', CustomerView.as_view(), name='customers'),
    # path('customers/<int:pk>/', CustomerDetailView.as_view(), name='customer-details'),
    # path('customers/<int:pk>/update/', CustomerUpdateView.as_view(), name='customer-update'),
    # path('customers/<int:pk>/delete/', CustomerDeleteView.as_view(), name='customer-delete'),
    # path('customers/add/', CustomerCreateView.as_view(), name='customer-add'),
    path('customers/import/', CustomerImportView.as_view(), name='customer-import'),    


    # ------------ Orders ------------
    path('orders/', OrderView.as_view(), name='orders'),
    # path('customers/<int:pk>/', CustomerDetailView.as_view(), name='customer-details'),
    # path('customers/<int:pk>/update/', CustomerUpdateView.as_view(), name='customer-update'),
    # path('customers/<int:pk>/delete/', CustomerDeleteView.as_view(), name='customer-delete'),
    # path('customers/add/', CustomerCreateView.as_view(), name='customer-add'),
    # path('customers/import/', CustomerImportView.as_view(), name='customer-import'),  
    
]