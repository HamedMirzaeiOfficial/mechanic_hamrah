from django.contrib import admin
from . models import *


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'audience', 'views', 'reed_time', 'code', 'publish', 'get_created_at',)
    list_filter = ('audience', 'publish', 'category')
    readonly_fields = ('get_created_at', 'get_updated_at', 'slug', 'code')
    list_per_page = 10
    search_fields = ('title', 'body', 'code')
    autocomplete_fields = ('category', 'tags')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'ordering', 'views', 'menu', 'code', 'get_created_at',)
    readonly_fields = ('get_created_at', 'get_updated_at',  'slug', 'code') 
    list_per_page = 10
    search_fields = ('title',  'code')



@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('title', 'views', 'code', 'get_created_at',)
    readonly_fields = ('get_created_at', 'get_updated_at', 'slug', 'code') 
    list_per_page = 10
    search_fields = ('title', 'code')