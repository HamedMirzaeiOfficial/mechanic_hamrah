from django.urls import path
from . views import *

app_name = 'blog'


urlpatterns = [
    path('', BlogView.as_view(), name='articles'),
    path('<str:slug>/', BlogDetailView.as_view(), name='article-details'),
]
