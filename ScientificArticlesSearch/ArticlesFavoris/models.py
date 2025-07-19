from django.db import models
from django.core.exceptions import ValidationError
from Authentication.models import User
from Articles.models import Article

class ArticleFavoris(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='favorited_by')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorite_articles')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.article.titre[:50]}"
    
    def clean(self):
        # Ensure article is validated before adding to favorites
        if not self.article.is_validated:
            raise ValidationError("Cannot add non-validated articles to favorites.")
        
        # Ensure only regular users can add favorites
        if hasattr(self.user, 'user_type') and self.user.user_type != 'User':
            raise ValidationError("Only regular users can add articles to favorites.")
    
    class Meta:
        unique_together = ('user', 'article')  # Prevent duplicate favorites
        verbose_name = "Article Favori"
        verbose_name_plural = "Articles Favoris"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['article']),
        ]