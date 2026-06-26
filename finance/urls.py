from django.urls import path
from .views import *

app_name = 'finance'


urlpatterns = [
    path('wallets/', WalletView.as_view(), name='wallets'), 
    path('wallets/export/', WalletExportExcelView.as_view(), name='wallet-export'),
    path('wallets/<slug:slug>/', WalletDetailView.as_view(), name='wallet_detail'),

    path('wallet_detail/<slug:slug>/', WalletDetailView.as_view(), name='wallet_detail'),
    path("wallet_add/", WalletCreateView.as_view(), name="wallet_add"),
    path('wallet_update/<slug:slug>/', WalletUpdateView.as_view(), name='wallet_update'),

    path('transaction_delete/<int:pk>/', TransactionDeleteView.as_view(), name='transaction_delete'),
    path('transaction_update/<int:pk>/', TransactionUpdateView.as_view(), name='transaction_update'), 

    path('cost_centers/', CostCenterView.as_view(), name='cost_centers'),
    path('cost_centers/export/', CostCenterExportExcelView.as_view(), name='cost-center-export'),
    path('cost_center_add/', CostCenterCreateView.as_view(), name='cost_center_add'),
    path('cost_center_delete/<int:pk>/', CostCenterDeleteView.as_view(), name='cost_center_delete'), 
    path('cost_center_update/<int:pk>/', CostCenterUpdateView.as_view(), name='cost_center_update'),

    path('wallets_admin/', WalletTransactionAdminView.as_view(), name='wallets_admin'),
    
    # Financial Entries
    path('financial-entries/', FinancialEntryListView.as_view(), name='financial-entries'),
    path('financial-entries/add/', FinancialEntryCreateView.as_view(), name='financial-entry-add'),
    path('financial-entries/<int:pk>/', FinancialEntryDetailView.as_view(), name='financial-entry-detail'),
    path('financial-entries/<int:pk>/update/', FinancialEntryUpdateView.as_view(), name='financial-entry-update'),
    path('financial-entries/<int:pk>/update/ajax/', FinancialEntryUpdateAjaxView.as_view(), name='financial-entry-update-ajax'),
    path('financial-entries/<int:pk>/delete/', FinancialEntryDeleteView.as_view(), name='financial-entry-delete'),
    path('financial-entries/<int:pk>/get-data/', FinancialEntryGetDataView.as_view(), name='financial-entry-get-data'),
    path('financial-entries/<int:entry_id>/attachments/add/ajax/', FinancialEntryAttachmentCreateAjaxView.as_view(), name='financial-entry-attachment-add-ajax'),
    path('financial-entries/<int:entry_id>/attachments/<int:attachment_id>/delete/ajax/', FinancialEntryAttachmentDeleteAjaxView.as_view(), name='financial-entry-attachment-delete-ajax'),
    path('financial-entries/export/', FinancialEntryExportExcelView.as_view(), name='financial-entry-export'),
    path('financial-entries/import/', FinancialEntryImportView.as_view(), name='financial-entry-import'),
    path('financial-entries/import/template/', FinancialEntryImportTemplateDownloadView.as_view(), name='financial-entry-import-template'),
    path('financial-entries/import/confirm/', FinancialEntryImportConfirmView.as_view(), name='financial-entry-import-confirm'),
    
    # Financial Tags
    path('financial-tags/', FinancialTagListView.as_view(), name='financial-tags'),
    path('financial-tags/export/', FinancialTagExportExcelView.as_view(), name='financial-tag-export'),
    path('financial-tags/add/', FinancialTagCreateView.as_view(), name='financial-tag-add'),
    path('financial-tags/<int:pk>/update/', FinancialTagUpdateView.as_view(), name='financial-tag-update'),
    path('financial-tags/<int:pk>/delete/', FinancialTagDeleteView.as_view(), name='financial-tag-delete'),
    
    # Financial Accounts
    path('financial-accounts/', FinancialAccountListView.as_view(), name='financial-accounts'),
    path('financial-accounts/add/', FinancialAccountCreateView.as_view(), name='financial-account-add'),
    path('financial-accounts/<int:pk>/update/', FinancialAccountUpdateView.as_view(), name='financial-account-update'),
    path('financial-accounts/<int:pk>/delete/', FinancialAccountDeleteView.as_view(), name='financial-account-delete'),
    path('financial-accounts/export/', FinancialAccountExportExcelView.as_view(), name='financial-account-export'),
    
    # Financial Dashboard
    path('dashboard/', FinancialDashboardView.as_view(), name='financial-dashboard'),
    path('dashboard/export/', FinancialDashboardExportExcelView.as_view(), name='financial-dashboard-export'),
    path('dashboard/salary-cost-details/', get_salary_cost_details, name='salary-cost-details'),
    path('dashboard/project-details/', get_project_details, name='project-details'),
    path('dashboard/project-entries/', get_project_entries, name='project-entries'),
    path('dashboard/project-approved-work-details/', get_project_approved_work_details, name='project-approved-work-details'),
    path('dashboard/payment-delay-report/', PaymentDelayReportView.as_view(), name='payment-delay-report'),
    
    # User Salary History
    path('salary-history/', UserSalaryHistoryListView.as_view(), name='salary-history-list'),
    path('salary-history/add/', UserSalaryHistoryCreateView.as_view(), name='salary-history-add'),
    path('salary-history/<int:pk>/update/', UserSalaryHistoryUpdateView.as_view(), name='salary-history-update'),
    path('salary-history/<int:pk>/delete/', UserSalaryHistoryDeleteView.as_view(), name='salary-history-delete'),
    path('salary-history/export/', UserSalaryHistoryExportExcelView.as_view(), name='salary-history-export'),
    path('salary-history/missing-coverage/', MissingSalaryCoverageReportView.as_view(), name='salary-history-missing-coverage'),
    
    # Pre Invoices
    path('pre-invoices/', PreInvoiceListView.as_view(), name='pre-invoices'),
    path('pre-invoices/add/', PreInvoiceCreateView.as_view(), name='pre-invoice-add'),
    path('pre-invoices/<int:pk>/update/', PreInvoiceUpdateView.as_view(), name='pre-invoice-update'),
    path('pre-invoices/<int:pk>/delete/', PreInvoiceDeleteView.as_view(), name='pre-invoice-delete'),
    path('pre-invoices/<int:pk>/get-data/', PreInvoiceGetDataView.as_view(), name='pre-invoice-get-data'),
    path('pre-invoices/<int:pk>/finance-status/', PreInvoiceFinanceStatusUpdateView.as_view(), name='pre-invoice-finance-status'),
    path('pre-invoices/export/', PreInvoiceExportExcelView.as_view(), name='pre-invoice-export'),

]
