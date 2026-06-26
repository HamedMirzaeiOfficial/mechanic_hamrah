from django.contrib import admin
from .models import(
    CompanyBrand,
    License,
    ContactUs,
)


@admin.register(CompanyBrand)
class CompanyBrandAdmin(admin.ModelAdmin):
    list_display = ('title', 'image', 'ordering', 'get_created_at')


@admin.register(License)
class LicenseAdmin(admin.ModelAdmin):
    list_display = ('title', 'image', 'ordering', 'get_created_at')


@admin.register(ContactUs)
class ContactUsAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email')