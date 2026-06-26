from rest_framework import serializers

from accounts.forms import MHPhoneForm, MHRegisterForm, MHWorkshopRegisterForm
from blog.models import Article, Category, Tag
from intro.models import ContactUs


class PhoneSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=11)

    def validate(self, attrs):
        form = MHPhoneForm(attrs)
        if not form.is_valid():
            raise serializers.ValidationError(form.errors)
        return form.cleaned_data


class CustomerRegisterSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=11)
    national_id = serializers.CharField(max_length=10)

    def validate(self, attrs):
        form = MHRegisterForm(attrs)
        if not form.is_valid():
            raise serializers.ValidationError(form.errors)
        return form.cleaned_data


class WorkshopRegisterSerializer(CustomerRegisterSerializer):
    business_name = serializers.CharField(max_length=200)

    def validate(self, attrs):
        form = MHWorkshopRegisterForm(attrs)
        if not form.is_valid():
            raise serializers.ValidationError(form.errors)
        return form.cleaned_data


class OtpVerifySerializer(serializers.Serializer):
    session_token = serializers.CharField()
    otp = serializers.CharField(max_length=5, min_length=5)


class ResendOtpSerializer(serializers.Serializer):
    session_token = serializers.CharField()


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'title', 'slug')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'title', 'slug', 'ordering')


class ArticleListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    created_at_jalali = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = (
            'id', 'title', 'slug', 'meta_title', 'meta_description', 'audience',
            'category', 'reed_time', 'views', 'thumbnail_url',
            'created_at', 'created_at_jalali',
        )

    def get_created_at_jalali(self, obj):
        return obj.get_shamsi_created_at()

    def get_thumbnail_url(self, obj):
        if not obj.thumbnail:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.thumbnail.url)
        return obj.thumbnail.url


class ArticleDetailSerializer(ArticleListSerializer):
    tags = TagSerializer(many=True, read_only=True)
    related_articles = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ('body', 'tags', 'related_articles')

    def get_related_articles(self, obj):
        from blog.services import filter_articles_by_audience

        related_audience = obj.audience if obj.audience != 'all' else 'customer'
        related = filter_articles_by_audience(
            Article.published.filter(category=obj.category).exclude(pk=obj.pk),
            related_audience,
        )[:3]
        return ArticleListSerializer(related, many=True, context=self.context).data


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUs
        fields = ('full_name', 'email', 'message')
