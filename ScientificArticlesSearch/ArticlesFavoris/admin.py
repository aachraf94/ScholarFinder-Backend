from django.contrib import admin
from .models import ArticleFavoris


@admin.register(ArticleFavoris)
class ArticleFavorisAdmin(admin.ModelAdmin):
    list_display = ['user', 'article_title', 'created_at', 'is_article_validated']
    list_filter = ['created_at', 'article__is_validated', 'user__user_type']
    search_fields = ['user__username', 'user__email', 'article__titre']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['user', 'article']
    
    def article_title(self, obj):
        return obj.article.titre[:50] + "..." if len(obj.article.titre) > 50 else obj.article.titre
    article_title.short_description = 'Article Title'
    
    def is_article_validated(self, obj):
        return obj.article.is_validated
    is_article_validated.short_description = 'Article Validated'
    is_article_validated.boolean = True
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'article')
