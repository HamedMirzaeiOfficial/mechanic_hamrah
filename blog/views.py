from django.shortcuts import redirect
from django.views import generic

from .models import Article
from .services import (
    AUDIENCE_CUSTOMER,
    AUDIENCE_WORKSHOP,
    allowed_audiences_for_user,
    filter_articles_by_audience,
    get_blog_list_url_name,
    resolve_audience_from_request,
)


class BlogIndexView(generic.View):
    def get(self, request, *args, **kwargs):
        audience = resolve_audience_from_request(request)
        return redirect(get_blog_list_url_name(audience))


class BlogAudienceListView(generic.ListView):
    model = Article
    template_name = 'blog/articles_list.html'
    context_object_name = 'articles'
    paginate_by = 20
    audience = AUDIENCE_CUSTOMER

    def get_queryset(self):
        qs = Article.published.all().select_related('category')
        return filter_articles_by_audience(qs, self.audience)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['blog_audience'] = self.audience
        if self.audience == AUDIENCE_WORKSHOP:
            context['page_title'] = 'مقالات تعمیرکاران'
            context['page_tag'] = 'کارگاه'
            context['page_desc'] = 'راهنماهای فنی، مدیریت کارگاه، فاکتورنویسی و نکات تخصصی برای مکانیک‌ها'
            context['other_audience_url'] = 'blog:customer-articles'
            context['other_audience_label'] = 'مقالات مشتریان'
        else:
            context['page_title'] = 'مقالات مشتریان'
            context['page_tag'] = 'خودرو'
            context['page_desc'] = 'نگهداری خودرو، سرویس‌های دوره‌ای و راهنماهای کاربردی برای رانندگان'
            context['other_audience_url'] = 'blog:workshop-articles'
            context['other_audience_label'] = 'مقالات تعمیرکاران'
        return context


class CustomerBlogView(BlogAudienceListView):
    audience = AUDIENCE_CUSTOMER


class WorkshopBlogView(BlogAudienceListView):
    audience = AUDIENCE_WORKSHOP


class BlogDetailView(generic.DetailView):
    model = Article
    template_name = 'blog/article_details.html'

    def get_queryset(self):
        qs = Article.published.all().select_related('category').prefetch_related('tags')
        allowed = allowed_audiences_for_user(self.request.user)
        return qs.filter(audience__in=allowed)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = context['object']
        list_url_name = get_blog_list_url_name(
            article.audience if article.audience != 'all' else resolve_audience_from_request(self.request),
        )
        context['blog_list_url_name'] = list_url_name
        context['related_articles'] = (
            filter_articles_by_audience(
                Article.published.filter(category=article.category).exclude(pk=article.pk),
                article.audience if article.audience != 'all' else AUDIENCE_CUSTOMER,
            )[:3]
        )
        if article.audience == AUDIENCE_WORKSHOP:
            context['mh_landing_nav'] = 'blog_workshop'
        elif article.audience == AUDIENCE_CUSTOMER:
            context['mh_landing_nav'] = 'blog_customer'
        return context
