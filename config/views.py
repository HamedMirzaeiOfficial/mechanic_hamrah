from django.views import generic
from django.contrib.auth.mixins import LoginRequiredMixin


class TestView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'test.html'