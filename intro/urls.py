from django.urls import path
from .views import (
    IntroView, 
    QuestionsView,
    ProductsView,
    ProductِDetailsView,
    PricingView,
    AboutView,
    ContactView
)

app_name = 'intro'

urlpatterns = [
    path('', IntroView.as_view(), name='index'),
    path('questions/', QuestionsView.as_view(), name='questions'),   
    path('products/', ProductsView.as_view(), name='products'),   
    path('product-details/', ProductِDetailsView.as_view(), name='product-details'),   
    path('pricing/', PricingView.as_view(), name='pricing'),   
    path('about/', AboutView.as_view(), name='about'),   
    path('contact/', ContactView.as_view(), name='contact'),   
]
