from re import template
from django.db.models.query import QuerySet
from django.http import HttpResponse, HttpResponseRedirect, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.views import LoginView as BaseLoginView
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views import generic
from django.contrib.auth.views import PasswordChangeView
from .models import *
from main.models import *
from django.db.models import *
from django.contrib import messages
from django import forms
import requests
from config.settings import KAVENEGAR_API_KEY
from django.core.mail import EmailMessage
from django.template.loader import get_template
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from main.utils import *
from django.contrib.auth import authenticate, login
import os


class BlogView(generic.ListView):
    model = Article
    template_name = 'blog/articles_list.html'
    context_object_name = 'articles'
    paginate_by = 20

    def get_queryset(self):
        qs = Article.published.all()
        return qs
    


class BlogDetailView(generic.DetailView):
    model = Article
    template_name = 'blog/article_details.html'

    def get_queryset(self):
        qs = Article.published.all()
        return qs