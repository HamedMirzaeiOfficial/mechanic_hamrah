import django_filters
from crm.models import (
    Customer, 
    Product, 
    ProductCategory,
    Order,
    Line,
    Lead,
    Activity
)


class ProductFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Product
        fields = ['title', 'line']



class LineFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Line
        fields = ['title', ]



class ProductCategoryFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = ProductCategory
        fields = ['title']


class CustomerFilter(django_filters.FilterSet):
    full_name = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Customer
        fields = '__all__'


class OrderFilter(django_filters.FilterSet):

    class Meta:
        model = Order
        fields = '__all__'