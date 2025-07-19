from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class SearchAnalytics(models.Model):
    """Model to track search queries and analytics"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    query = models.CharField(max_length=500)
    filters = models.TextField(blank=True)
    results_count = models.IntegerField(default=0)
    search_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    def __str__(self):
        user_str = self.user.username if self.user else 'Anonymous'
        return f"{user_str} - {self.query[:50]} - {self.search_date.strftime('%Y-%m-%d %H:%M')}"
    
    class Meta:
        verbose_name = "Search Analytics"
        verbose_name_plural = "Search Analytics"
        ordering = ['-search_date']
        indexes = [
            models.Index(fields=['query', '-search_date']),
            models.Index(fields=['user', '-search_date']),
            models.Index(fields=['-search_date']),
        ]


class PopularSearch(models.Model):
    """Model to track popular search terms"""
    query = models.CharField(max_length=500, unique=True)
    search_count = models.IntegerField(default=1)
    last_searched = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.query} ({self.search_count} searches)"
    
    class Meta:
        verbose_name = "Popular Search"
        verbose_name_plural = "Popular Searches"
        ordering = ['-search_count', '-last_searched']


