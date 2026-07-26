from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

app_name = 'api'

urlpatterns = [
    path('auth/customer/register/', views.CustomerRegisterAPIView.as_view(), name='customer-register'),
    path('auth/customer/login/', views.CustomerLoginAPIView.as_view(), name='customer-login'),
    path('auth/customer/verify/', views.CustomerVerifyAPIView.as_view(), name='customer-verify'),
    path('auth/customer/resend-otp/', views.CustomerResendOtpAPIView.as_view(), name='customer-resend-otp'),

    path('auth/workshop/register/', views.WorkshopRegisterAPIView.as_view(), name='workshop-register'),
    path('auth/workshop/login/', views.WorkshopLoginAPIView.as_view(), name='workshop-login'),
    path('auth/workshop/verify/', views.WorkshopVerifyAPIView.as_view(), name='workshop-verify'),
    path('auth/workshop/resend-otp/', views.WorkshopResendOtpAPIView.as_view(), name='workshop-resend-otp'),

    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/me/', views.MeAPIView.as_view(), name='me'),

    path('home/', views.HomeAPIView.as_view(), name='home'),
    path('blog/articles/', views.ArticleListAPIView.as_view(), name='blog-articles'),
    path('blog/articles/<slug:slug>/', views.ArticleDetailAPIView.as_view(), name='blog-article-detail'),
    path('blog/categories/', views.CategoryListAPIView.as_view(), name='blog-categories'),

    path('contact/', views.ContactAPIView.as_view(), name='contact'),

    path('tools/', views.ToolsIndexAPIView.as_view(), name='tools'),
    path('tools/price-estimate/', views.PriceEstimateAPIView.as_view(), name='tools-price-estimate'),
    path('tools/service-prices/', views.OnlineServicePricesAPIView.as_view(), name='tools-service-prices'),
    path('tools/parts-search/', views.PartsSearchAPIView.as_view(), name='tools-parts-search'),
    path('tools/oil-interval/', views.OilIntervalAPIView.as_view(), name='tools-oil-interval'),
    path('tools/tire-pressure/', views.TirePressureAPIView.as_view(), name='tools-tire-pressure'),
    path('tools/fuel-consumption/', views.FuelConsumptionAPIView.as_view(), name='tools-fuel-consumption'),
    path('tools/maintenance-checklist/', views.MaintenanceChecklistAPIView.as_view(), name='tools-checklist'),
    path('tools/find-workshop/', views.FindWorkshopAPIView.as_view(), name='tools-find-workshop'),
    path('business-categories/', views.BusinessCategoriesAPIView.as_view(), name='business-categories'),
    path('tools/unit-converter/', views.UnitConverterAPIView.as_view(), name='tools-unit-converter'),
    path('tools/parts-markup/', views.PartsMarkupAPIView.as_view(), name='tools-parts-markup'),
    path('tools/labor-cost/', views.LaborCostAPIView.as_view(), name='tools-labor-cost'),
    path('tools/oil-viscosity/', views.OilViscosityAPIView.as_view(), name='tools-oil-viscosity'),
    path('tools/torque-guide/', views.TorqueGuideAPIView.as_view(), name='tools-torque-guide'),
    path('tools/obd-codes/', views.ObdCodesAPIView.as_view(), name='tools-obd-codes'),
    path('tools/battery-guide/', views.BatteryGuideAPIView.as_view(), name='tools-battery-guide'),
    path('tools/warning-lights/', views.WarningLightsAPIView.as_view(), name='tools-warning-lights'),
    path('workshop/dashboard/', views.WorkshopDashboardAPIView.as_view(), name='workshop-dashboard'),
    path('workshop/invoices/', views.WorkshopInvoiceListCreateAPIView.as_view(), name='workshop-invoices'),
    path('workshop/invoices/<int:pk>/pdf/', views.WorkshopInvoicePdfAPIView.as_view(), name='workshop-invoice-pdf'),
    path('workshop/settings/', views.WorkshopSettingsAPIView.as_view(), name='workshop-settings'),
    path('workshop/accounting/', views.WorkshopAccountingReportAPIView.as_view(), name='workshop-accounting'),
    path('workshop/expenses/', views.WorkshopExpenseListCreateAPIView.as_view(), name='workshop-expenses'),
    path('workshop/customers/', views.WorkshopCustomerCreateAPIView.as_view(), name='workshop-customers'),
    path('workshop/featured-upgrade/', views.WorkshopFeaturedUpgradeAPIView.as_view(), name='workshop-featured-upgrade'),
    path('workshop/<int:workshop_id>/review/', views.WorkshopReviewAPIView.as_view(), name='workshop-review'),
    path('workshop/<int:workshop_id>/reviews/', views.WorkshopReviewsListAPIView.as_view(), name='workshop-reviews'),
    path('me/vehicles/', views.CustomerVehicleListCreateAPIView.as_view(), name='me-vehicles'),
    path('me/vehicles/<int:pk>/', views.CustomerVehicleDetailAPIView.as_view(), name='me-vehicle-detail'),
    path('me/service-book/', views.CustomerServiceBookAPIView.as_view(), name='me-service-book'),
    path('me/appointments/', views.CustomerAppointmentsAPIView.as_view(), name='me-appointments'),
    path('me/appointments/<int:pk>/cancel/', views.CustomerAppointmentCancelAPIView.as_view(), name='me-appointment-cancel'),
    path('workshop/vehicles/', views.WorkshopVehicleListCreateAPIView.as_view(), name='workshop-vehicles'),
    path('workshop/vehicles/<int:vehicle_id>/services/', views.WorkshopVehicleServicesAPIView.as_view(), name='workshop-vehicle-services'),
    path('workshop/reminders/', views.WorkshopRemindersAPIView.as_view(), name='workshop-reminders'),
    path('workshop/reminders/<int:pk>/', views.WorkshopRemindersDetailAPIView.as_view(), name='workshop-reminder-detail'),
    path('workshop/sms/quota/', views.WorkshopSmsQuotaAPIView.as_view(), name='workshop-sms-quota'),
    path('workshop/sms/config/', views.WorkshopSmsConfigAPIView.as_view(), name='workshop-sms-config'),
    path('workshop/sms/send/', views.WorkshopSmsSendAPIView.as_view(), name='workshop-sms-send'),
    path('workshop/customer-segments/', views.WorkshopCustomerSegmentsAPIView.as_view(), name='workshop-customer-segments'),
    path('workshop/appointments/', views.WorkshopAppointmentsAPIView.as_view(), name='workshop-appointments'),
    path('workshop/appointments/<int:pk>/', views.WorkshopAppointmentStatusAPIView.as_view(), name='workshop-appointment-status'),

    path('gps/products/', views.GpsProductsAPIView.as_view(), name='gps-products'),
    path('gps/orders/', views.GpsOrdersAPIView.as_view(), name='gps-orders'),
    path('gps/devices/', views.GpsDevicesAPIView.as_view(), name='gps-devices'),
    path('gps/ingest/', views.GpsIngestAPIView.as_view(), name='gps-ingest'),

    path('notifications/register/', views.FCMRegisterAPIView.as_view(), name='fcm-register'),
]
