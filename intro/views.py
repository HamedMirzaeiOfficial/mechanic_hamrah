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

    # def get(self, request, *args, **kwargs):
    #     if request.user.is_authenticated:
    #         return redirect('main:dashboard')
    #     return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["company_brands"] = CompanyBrand.objects.all()
        context["licenses"] = License.objects.all()
        context["articles"] = Article.published.all()[:3]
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
