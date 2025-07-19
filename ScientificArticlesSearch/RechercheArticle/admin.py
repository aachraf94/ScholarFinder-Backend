from django.contrib import admin
from .models import SearchAnalytics, PopularSearch


@admin.register(SearchAnalytics)
class SearchAnalyticsAdmin(admin.ModelAdmin):
    list_display = ['query', 'user', 'results_count', 'search_date']
    list_filter = ['search_date', 'results_count', 'user__user_type']
    search_fields = ['query', 'user__username', 'user__email']
    readonly_fields = ['search_date']
    date_hierarchy = 'search_date'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(PopularSearch)
class PopularSearchAdmin(admin.ModelAdmin):
    list_display = ['query', 'search_count', 'last_searched']
    list_filter = ['last_searched']
    search_fields = ['query']
    readonly_fields = ['last_searched']
    ordering = ['-search_count', '-last_searched']
