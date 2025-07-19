from django.contrib import admin
from .models import ModerationAction


@admin.register(ModerationAction)
class ModerationActionAdmin(admin.ModelAdmin):
    list_display = ['moderator', 'action_type', 'target_user_display', 'created_at']
    list_filter = ['action_type', 'created_at', 'moderator__user_type']
    search_fields = [
        'moderator__username', 
        'target_user__username', 
        'description'
    ]
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    
    def target_user_display(self, obj):
        return obj.target_user.username if obj.target_user else 'N/A'
    target_user_display.short_description = 'Target User'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('moderator', 'target_user')
