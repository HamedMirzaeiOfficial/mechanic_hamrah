from django.urls import path
from .views import GpsIndexView, GpsOrderView

app_name = 'tracking'

urlpatterns = [
    path('', GpsIndexView.as_view(), name='gps-index'),
    path('order/', GpsOrderView.as_view(), name='gps-order'),
]
