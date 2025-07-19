from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from .models import ArticleFavoris
from .serializers import (
    ArticleFavorisSerializer, 
    ArticleFavorisReadSerializer, 
    ArticleFavorisCreateSerializer
)
from Articles.models import Article
from Authentication.models import User
from .CustomPermissions import IsAuth, IsAdmin, IsModerator
from rest_framework.permissions import AllowAny, IsAuthenticated
from Articles.serializers import ArticleSerializer
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
import logging

logger = logging.getLogger(__name__)


class ArticleFavorisViewSet(viewsets.ModelViewSet):
    serializer_class = ArticleFavorisSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter favorites by current user"""
        return ArticleFavoris.objects.filter(user=self.request.user).select_related('article', 'user')
    
    def get_serializer_class(self):
        """Use different serializers for different actions"""
        if self.action == 'list' or self.action == 'retrieve':
            return ArticleFavorisReadSerializer
        elif self.action == 'create':
            return ArticleFavorisCreateSerializer
        return ArticleFavorisSerializer
    
    @swagger_auto_schema(
        operation_description="Get all articles in favorites. User ID is retrieved from authentication token.",
        responses={
            200: ArticleFavorisReadSerializer(many=True),
            401: "Unauthorized",
            500: "Internal server error"
        }
    )
    def list(self, request, *args, **kwargs):
        try:
            # Check user type
            if hasattr(request.user, 'user_type') and request.user.user_type != 'User':
                return Response(
                    {'error': 'Only regular users can access favorites.'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            queryset = self.get_queryset()
            serializer = self.get_serializer(queryset, many=True)
            
            logger.info(f"User {request.user.username} retrieved {len(serializer.data)} favorite articles")
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error retrieving favorites for user {request.user.username}: {str(e)}")
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @swagger_auto_schema(
        request_body=ArticleFavorisCreateSerializer,
        operation_description="Add an article to favorites. User ID is retrieved from authentication token.",
        responses={
            201: openapi.Response('Article added to favorites successfully.'),
            400: openapi.Response('Bad request - validation error.'),
            403: openapi.Response('Forbidden - user type not allowed.'),
            404: openapi.Response('Article not found.'),
            409: openapi.Response('Article already in favorites.'),
            500: openapi.Response('Internal server error.'),
        }
    )
    def create(self, request, *args, **kwargs):
        try:
            # Check user type
            if hasattr(request.user, 'user_type') and request.user.user_type != 'User':
                return Response(
                    {'error': 'Only regular users can add articles to favorites.'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            serializer = self.get_serializer(data=request.data)
            if serializer.is_valid():
                try:
                    favorite = serializer.save()
                    logger.info(f"User {request.user.username} added article {favorite.article.id} to favorites")
                    return Response(
                        {'message': 'Article added to favorites successfully.'}, 
                        status=status.HTTP_201_CREATED
                    )
                except IntegrityError:
                    return Response(
                        {'error': 'Article is already in favorites.'}, 
                        status=status.HTTP_409_CONFLICT
                    )
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Error adding article to favorites for user {request.user.username}: {str(e)}")
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_description="Remove an article from favorites by article ID.",
        responses={
            204: "Article removed from favorites successfully.",
            403: "Forbidden - user type not allowed.",
            404: "Article not found in favorites.",
            500: "Internal server error."
        }
    )
    def destroy(self, request, *args, **kwargs):
        try:
            # Check user type
            if hasattr(request.user, 'user_type') and request.user.user_type != 'User':
                return Response(
                    {'error': 'Only regular users can remove articles from favorites.'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            article_id = kwargs.get('pk')
            try:
                favorite = ArticleFavoris.objects.get(user=request.user, article_id=article_id)
                favorite.delete()
                logger.info(f"User {request.user.username} removed article {article_id} from favorites")
                return Response(
                    {'message': 'Article removed from favorites successfully.'}, 
                    status=status.HTTP_204_NO_CONTENT
                )
            except ArticleFavoris.DoesNotExist:
                return Response(
                    {'error': 'Article not found in favorites.'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
                
        except Exception as e:
            logger.error(f"Error removing article from favorites for user {request.user.username}: {str(e)}")
            return Response(
                {'error': 'Internal server error'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    # Disable unused actions
    def update(self, request, *args, **kwargs):
        return Response(
            {'error': 'Method not allowed'}, 
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )
    
    def partial_update(self, request, *args, **kwargs):
        return Response(
            {'error': 'Method not allowed'}, 
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )
