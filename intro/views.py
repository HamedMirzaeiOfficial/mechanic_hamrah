from django.shortcuts import render, redirect
from django.views import generic
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import (
    CompanyBrand,
    License,
    ContactUs,
)
from blog.models import Article

class IntroView(generic.TemplateView):
    template_name = 'intro/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from blog.services import filter_articles_by_audience

        context["company_brands"] = CompanyBrand.objects.all()
        context["licenses"] = License.objects.all()
        context["customer_articles"] = filter_articles_by_audience(
            Article.published.all(), 'customer',
        )[:3]
        context["workshop_articles"] = filter_articles_by_audience(
            Article.published.all(), 'workshop',
        )[:3]
        return context
    


class QuestionsView(generic.TemplateView):
    template_name = 'intro/questions.html'
    
class ProductsView(generic.TemplateView):
    template_name = 'intro/products.html'    
    
class ProductِDetailsView(generic.TemplateView):
    template_name = 'intro/product-details.html' 
    
class PricingView(generic.TemplateView):
    template_name = 'intro/pricing.html'
    
class AboutView(generic.TemplateView):
    template_name = 'intro/about.html' 
    
class ContactView(SuccessMessageMixin, generic.CreateView):
    model = ContactUs
    fields = '__all__'
    template_name = 'intro/contact.html' 
    success_message = 'پیام شما با موفقیت ثبت گردید. به زودی با شما تماس خواهیم گرفت. با تشکر'
    success_url = '.'
