from django.urls import path
from .views import (
    ToolsIndexView,
    PriceEstimateView,
    OilIntervalView,
    TirePressureView,
    FuelConsumptionView,
    UnitConverterView,
    PartsMarkupView,
    LaborCostView,
    OilViscosityView,
    TorqueGuideView,
    ObdCodesView,
    BatteryGuideView,
    WarningLightsView,
    MaintenanceChecklistView,
    ServiceReminderView,
    FindWorkshopView,
    FindWorkshopSearchView,
    WorkshopReviewView,
)
from tracking.views import GpsIndexView, GpsOrderView

app_name = 'tools'

urlpatterns = [
    path('', ToolsIndexView.as_view(), name='index'),
    path('price-estimate/', PriceEstimateView.as_view(), name='price-estimate'),
    path('oil-interval/', OilIntervalView.as_view(), name='oil-interval'),
    path('tire-pressure/', TirePressureView.as_view(), name='tire-pressure'),
    path('fuel-consumption/', FuelConsumptionView.as_view(), name='fuel-consumption'),
    path('unit-converter/', UnitConverterView.as_view(), name='unit-converter'),
    path('parts-markup/', PartsMarkupView.as_view(), name='parts-markup'),
    path('labor-cost/', LaborCostView.as_view(), name='labor-cost'),
    path('oil-viscosity/', OilViscosityView.as_view(), name='oil-viscosity'),
    path('torque-guide/', TorqueGuideView.as_view(), name='torque-guide'),
    path('obd-codes/', ObdCodesView.as_view(), name='obd-codes'),
    path('battery-guide/', BatteryGuideView.as_view(), name='battery-guide'),
    path('warning-lights/', WarningLightsView.as_view(), name='warning-lights'),
    path('maintenance-checklist/', MaintenanceChecklistView.as_view(), name='maintenance-checklist'),
    path('service-reminder/', ServiceReminderView.as_view(), name='service-reminder'),
    path('find-workshop/', FindWorkshopView.as_view(), name='find-workshop'),
    path('find-workshop/search/', FindWorkshopSearchView.as_view(), name='find-workshop-search'),
    path('find-workshop/<int:workshop_id>/review/', WorkshopReviewView.as_view(), name='find-workshop-review'),
    path('gps/', GpsIndexView.as_view(), name='gps-index'),
    path('gps/order/', GpsOrderView.as_view(), name='gps-order'),
]
