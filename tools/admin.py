from django.contrib import admin

from .models import OnlineServicePrice, PartCatalog, PartStoreQuote


class PartStoreQuoteInline(admin.TabularInline):
    model = PartStoreQuote
    extra = 0
    fields = ('store_key', 'store_name', 'product_title', 'price', 'product_url', 'source', 'is_active', 'last_synced_at')
    readonly_fields = ('last_synced_at',)


@admin.register(OnlineServicePrice)
class OnlineServicePriceAdmin(admin.ModelAdmin):
    list_display = (
        'vehicle_type',
        'service_type',
        'parts_price_min',
        'parts_price_max',
        'labor_price_min',
        'labor_price_max',
        'source_name',
        'last_synced_at',
        'is_active',
    )
    list_filter = ('vehicle_type', 'service_type', 'is_active')
    search_fields = ('source_name',)
    ordering = ('vehicle_type', 'service_type')


@admin.register(PartCatalog)
class PartCatalogAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'category', 'vehicle_models', 'is_popular', 'is_active',
        'last_torob_sync_at', 'torob_sync_error',
    )
    list_filter = ('category', 'is_popular', 'is_active')
    search_fields = ('name', 'keywords', 'vehicle_models', 'slug', 'torob_search_query')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('last_torob_sync_at', 'torob_sync_error', 'torob_prk', 'torob_search_id')
    inlines = [PartStoreQuoteInline]
    actions = ['sync_from_torob']

    @admin.action(description='Sync selected parts from Torob')
    def sync_from_torob(self, request, queryset):
        from . import torob_sync

        synced = 0
        for part in queryset:
            _, ok = torob_sync.sync_part_from_torob(part, force=True)
            if ok:
                synced += 1
        self.message_user(request, f'{synced} parts synced from Torob')


@admin.register(PartStoreQuote)
class PartStoreQuoteAdmin(admin.ModelAdmin):
    list_display = ('part', 'store_name', 'store_key', 'price', 'source', 'is_active', 'last_synced_at')
    list_filter = ('source', 'store_key', 'is_active')
    search_fields = ('part__name', 'product_title', 'store_name')
    autocomplete_fields = ('part',)
