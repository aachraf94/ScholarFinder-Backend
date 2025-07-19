from rest_framework.viewsets import ModelViewSet
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from Authentication.models import User
from Authentication.serializers import UserSerializer
from .CustomPermissions import IsAdmin, IsModerator
from rest_framework.permissions import AllowAny, IsAuthenticated
from .utils import send_moderator_account_create_email
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from .models import ModerationAction
from .serializers import ModerationActionSerializer
import logging

logger = logging.getLogger('Moderation')


class ModerationView(ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated, IsAdmin)
    
    def get_queryset(self):
        """Get all moderators"""
        return User.objects.filter(user_type='Mod').select_related()
    
    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'email': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_EMAIL, description='Moderator email'),
                'username': openapi.Schema(type=openapi.TYPE_STRING, description='Moderator username'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='Moderator password'),
                'first_name': openapi.Schema(type=openapi.TYPE_STRING, description='Moderator first name'),
                'last_name': openapi.Schema(type=openapi.TYPE_STRING, description='Moderator last name'),
            },
            required=['email', 'username', 'password', 'first_name', 'last_name'],
        ),
        operation_description="Create a new moderator account",
        responses={
            201: openapi.Response('Moderator created successfully'),
            400: openapi.Response('Bad request - validation error'),
            500: openapi.Response('Internal server error'),
        }
    )
    def create(self, request, *args, **kwargs):
        required_fields = ['email', 'username', 'password', 'first_name', 'last_name']
        
        # Validate required fields
        for field in required_fields:
            if not request.data.get(field):
                return Response(
                    {'error': f'{field} is required.'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        email = request.data.get('email')
        username = request.data.get('username')
        password = request.data.get('password')
        first_name = request.data.get('first_name')
        last_name = request.data.get('last_name')
        
        # Validate email format
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError
        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {'error': 'Invalid email format.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate password strength
        if len(password) < 8:
            return Response(
                {'error': 'Password must be at least 8 characters long.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                # Check if user already exists
                if User.objects.filter(username=username).exists():
                    return Response(
                        {'error': 'User with this username already exists.'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if User.objects.filter(email=email).exists():
                    return Response(
                        {'error': 'User with this email already exists.'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Create moderator
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    user_type='Mod'
                )
                
                # Log moderation action
                ModerationAction.objects.create(
                    moderator=request.user,
                    action_type='CREATE_MODERATOR',
                    target_user=user,
                    description=f'Created moderator account for {username}'
                )
                
                # Send email notification
                try:
                    send_moderator_account_create_email(username, email, first_name, last_name, password)
                except Exception as e:
                    logger.warning(f"Failed to send email to {email}: {str(e)}")
                
                logger.info(f"Moderator {username} created by {request.user.username}")
                
                return Response(
                    {'message': 'Moderator created successfully'}, 
                    status=status.HTTP_201_CREATED
                )
                
        except IntegrityError as e:
            logger.error(f"Database error creating moderator: {str(e)}")
            return Response(
                {'error': 'A user with this information already exists.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error creating moderator: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'email': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_EMAIL),
                'username': openapi.Schema(type=openapi.TYPE_STRING),
                'first_name': openapi.Schema(type=openapi.TYPE_STRING),
                'last_name': openapi.Schema(type=openapi.TYPE_STRING),
            },
        ),
        operation_description="Update moderator information",
        responses={
            200: openapi.Response('Moderator updated successfully'),
            400: openapi.Response('Bad request - validation error'),
            404: openapi.Response('Moderator not found'),
            500: openapi.Response('Internal server error'),
        }
    )
    def update(self, request, *args, **kwargs):
        try:
            user = self.get_object()
            original_data = {
                'email': user.email,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
            }
            
            # Validate email if provided
            email = request.data.get('email', user.email)
            if email != user.email:
                from django.core.validators import validate_email
                from django.core.exceptions import ValidationError
                try:
                    validate_email(email)
                except ValidationError:
                    return Response(
                        {'error': 'Invalid email format.'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Check if email already exists
                if User.objects.filter(email=email).exclude(id=user.id).exists():
                    return Response(
                        {'error': 'User with this email already exists.'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Check if username already exists
            username = request.data.get('username', user.username)
            if username != user.username:
                if User.objects.filter(username=username).exclude(id=user.id).exists():
                    return Response(
                        {'error': 'User with this username already exists.'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Update user
            user.email = email
            user.username = username
            user.first_name = request.data.get('first_name', user.first_name)
            user.last_name = request.data.get('last_name', user.last_name)
            user.save()
            
            # Log moderation action
            changes = []
            for key, original_value in original_data.items():
                new_value = getattr(user, key)
                if original_value != new_value:
                    changes.append(f"{key}: {original_value} -> {new_value}")
            
            if changes:
                ModerationAction.objects.create(
                    moderator=request.user,
                    action_type='UPDATE_MODERATOR',
                    target_user=user,
                    description=f'Updated moderator: {"; ".join(changes)}'
                )
            
            logger.info(f"Moderator {user.username} updated by {request.user.username}")
            
            return Response(
                {'message': 'Moderator updated successfully'}, 
                status=status.HTTP_200_OK
            )
            
        except User.DoesNotExist:
            return Response(
                {'error': 'Moderator not found.'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error updating moderator: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'moderators_ids': openapi.Schema(
                    type=openapi.TYPE_ARRAY, 
                    items=openapi.Schema(type=openapi.TYPE_INTEGER), 
                    description='List of moderator IDs to delete'
                ),
            },
            required=['moderators_ids'],
        ),
        operation_description="Delete moderators by IDs",
        responses={
            200: openapi.Response('Moderators deleted successfully'),
            400: openapi.Response('Bad request - Please provide moderator IDs'),
            404: openapi.Response('No moderators found'),
            500: openapi.Response('Internal server error'),
        }
    )
    @action(detail=False, methods=['delete'], url_path='delete_by_ids', url_name='delete_by_ids')
    def delete_by_ids(self, request, *args, **kwargs):
        moderators_ids = request.data.get('moderators_ids')
        if not moderators_ids or not isinstance(moderators_ids, list):
            return Response(
                {'error': 'Please provide a list of moderator IDs.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate IDs are integers
        try:
            moderators_ids = [int(id_) for id_ in moderators_ids]
        except (ValueError, TypeError):
            return Response(
                {'error': 'All moderator IDs must be integers.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                moderators = self.get_queryset().filter(id__in=moderators_ids)
                if not moderators.exists():
                    return Response(
                        {'error': 'No moderators found with the provided IDs.'}, 
                        status=status.HTTP_404_NOT_FOUND
                    )
                
                # Log deletion actions
                for moderator in moderators:
                    ModerationAction.objects.create(
                        moderator=request.user,
                        action_type='DELETE_MODERATOR',
                        target_user=moderator,
                        description=f'Deleted moderator account: {moderator.username}'
                    )
                
                deleted_count = moderators.count()
                moderator_names = list(moderators.values_list('username', flat=True))
                
                moderators.delete()
                
                logger.info(f"Deleted {deleted_count} moderators by {request.user.username}: {moderator_names}")
                
                return Response(
                    {'message': f'{deleted_count} moderators deleted successfully'}, 
                    status=status.HTTP_200_OK
                )
                
        except Exception as e:
            logger.error(f"Error deleting moderators: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        operation_description="Get moderation actions history",
        responses={
            200: ModerationActionSerializer(many=True),
            403: "Forbidden",
        }
    )
    @action(detail=False, methods=['get'], url_path='actions', url_name='moderation_actions')
    def get_moderation_actions(self, request):
        """Get history of moderation actions"""
        try:
            actions = ModerationAction.objects.select_related('moderator', 'target_user').order_by('-created_at')
            
            # Pagination
            page = self.paginate_queryset(actions)
            if page is not None:
                serializer = ModerationActionSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = ModerationActionSerializer(actions, many=True)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Error retrieving moderation actions: {str(e)}")
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

