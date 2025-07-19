from rest_framework import serializers
from .models import ModerationAction


class ModerationActionSerializer(serializers.ModelSerializer):
    moderator_username = serializers.CharField(source='moderator.username', read_only=True)
    target_user_username = serializers.CharField(source='target_user.username', read_only=True)
    action_type_display = serializers.CharField(source='get_action_type_display', read_only=True)
    
    class Meta:
        model = ModerationAction
        fields = [
            'id', 'moderator_username', 'action_type', 'action_type_display',
            'target_user_username', 'description', 'ip_address', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
