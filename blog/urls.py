from django.urls import path
from .views import BlogIndexView, CustomerBlogView, WorkshopBlogView, BlogDetailView

app_name = 'blog'

urlpatterns = [
    path('', BlogIndexView.as_view(), name='articles'),
    path('customer/', CustomerBlogView.as_view(), name='customer-articles'),
    path('workshop/', WorkshopBlogView.as_view(), name='workshop-articles'),
    path('<str:slug>/', BlogDetailView.as_view(), name='article-details'),
]
