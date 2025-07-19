from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class ModerationAction(models.Model):
    """Model to track moderation actions for audit purposes"""
    
    ACTION_TYPES = [
        ('CREATE_MODERATOR', 'Create Moderator'),
        ('UPDATE_MODERATOR', 'Update Moderator'),
        ('DELETE_MODERATOR', 'Delete Moderator'),
        ('VALIDATE_ARTICLE', 'Validate Article'),
        ('REJECT_ARTICLE', 'Reject Article'),
        ('BAN_USER', 'Ban User'),
        ('UNBAN_USER', 'Unban User'),
    ]
    
    moderator = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='moderation_actions_performed'
    )
    action_type = models.CharField(max_length=50, choices=ACTION_TYPES)
    target_user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='moderation_actions_received'
    )
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        target = self.target_user.username if self.target_user else 'N/A'
        return f"{self.moderator.username} - {self.action_type} - {target} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    class Meta:
        verbose_name = "Moderation Action"
        verbose_name_plural = "Moderation Actions"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['moderator', '-created_at']),
            models.Index(fields=['action_type', '-created_at']),
            models.Index(fields=['-created_at']),
        ]
