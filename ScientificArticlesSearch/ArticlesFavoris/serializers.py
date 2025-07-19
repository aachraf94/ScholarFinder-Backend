from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import ArticleFavoris
from Articles.serializers import ArticleSerializer

class ArticleFavorisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArticleFavoris
        fields = "__all__"
        read_only_fields = ('user', 'created_at', 'updated_at')

    def validate_article(self, value):
        """Ensure the article is validated before adding to favorites"""
        if not value.is_validated:
            raise serializers.ValidationError("Cannot add non-validated articles to favorites.")
        return value

    def validate(self, data):
        """Check for duplicate favorites"""
        user = self.context['request'].user
        article = data.get('article')
        
        if ArticleFavoris.objects.filter(user=user, article=article).exists():
            raise serializers.ValidationError("This article is already in your favorites.")
        
        return data


class ArticleFavorisReadSerializer(serializers.ModelSerializer):
    """Read-only serializer with nested article data"""
    article = ArticleSerializer(read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ArticleFavoris
        fields = ['id', 'article', 'user_username', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ArticleFavorisCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating favorites with article_id"""
    article_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = ArticleFavoris
        fields = ['article_id']
    
    def validate_article_id(self, value):
        """Validate article exists and is validated"""
        from Articles.models import Article
        try:
            article = Article.objects.get(id=value)
            if not article.is_validated:
                raise serializers.ValidationError("Cannot add non-validated articles to favorites.")
            return article
        except Article.DoesNotExist:
            raise serializers.ValidationError("Article not found.")
    
    def create(self, validated_data):
        article = validated_data.pop('article_id')
        user = self.context['request'].user
        
        # Check for duplicates
        if ArticleFavoris.objects.filter(user=user, article=article).exists():
            raise serializers.ValidationError("This article is already in your favorites.")
        
        return ArticleFavoris.objects.create(user=user, article=article, **validated_data)