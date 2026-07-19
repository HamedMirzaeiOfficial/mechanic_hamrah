from django.contrib.sitemaps import Sitemap

from workshop.models import Workshop


class WorkshopPublicSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return (
            Workshop.objects
            .exclude(public_slug__isnull=True)
            .exclude(public_slug='')
            .order_by('pk')
        )

    def location(self, obj):
        return f'/w/{obj.public_slug}/'
