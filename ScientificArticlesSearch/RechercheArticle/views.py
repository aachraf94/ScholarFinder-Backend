import abc
import logging
import hashlib
from django.http import HttpResponse, JsonResponse
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from elasticsearch_dsl import Q
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response
from .CustomPermissions import IsAuth, IsAdmin, IsModerator
from rest_framework.permissions import AllowAny, IsAuthenticated
from Articles.documents import ArticleDocument
from .serializers import ArticleSearchResultSerializer, SearchAnalyticsSerializer
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from .models import SearchAnalytics

logger = logging.getLogger('RechercheArticle')

class PaginatedElasticSearchAPIView(APIView, LimitOffsetPagination):
    serializer_class = None
    document_class = None
    
    @abc.abstractmethod
    def generate_q_expression(self, query, filters):
        """This method should be overridden and return a Q() expression."""

    def create_cache_key(self, query, filters, page, page_size):
        """Create a unique cache key for the search query"""
        cache_data = {
            'query': query,
            'filters': filters,
            'page': page,
            'page_size': page_size
        }
        cache_string = str(sorted(cache_data.items()))
        return f"search_{hashlib.md5(cache_string.encode()).hexdigest()}"
    @method_decorator(cache_page(60 * 30))  # Cache the view for 30 minutes
    def get(self, request, query):
        try:
            filters = request.GET.dict()
            page = request.GET.get('page', 1)
            page_size = request.GET.get('page_size', 20)
            
            # Create cache key
            cache_key = self.create_cache_key(query, filters, page, page_size)
            
            # Try to get from cache first
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f'Cache hit for query: "{query}"')
                return Response(cached_result)

            # If not in cache, perform search
            q = self.generate_q_expression(query, filters)
            search = self.document_class.search().query(q)
            response = search.execute()

            total_hits = response.hits.total.value
            logger.info(f'Found {total_hits} hit(s) for query: "{query}"')

            # Log search analytics
            if hasattr(request.user, 'id'):
                SearchAnalytics.objects.create(
                    user_id=request.user.id if request.user.is_authenticated else None,
                    query=query,
                    filters=str(filters),
                    results_count=total_hits
                )

            results = self.paginate_queryset(response, request, view=self)
            serializer = self.get_serializer(results, many=True)
            paginated_response = self.get_paginated_response(serializer.data)
            
            # Cache the result
            cache.set(cache_key, paginated_response.data, timeout=1800)
            
            return paginated_response
            
        except Exception as e:
            logger.error(f"Search error for query '{query}': {str(e)}", exc_info=True)
            return Response(
                {'error': 'An error occurred while searching. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def get_serializer(self, *args, **kwargs):
        return self.serializer_class(*args, **kwargs)


class SearchArticles(PaginatedElasticSearchAPIView):
    serializer_class = ArticleSearchResultSerializer
    document_class = ArticleDocument
    permission_classes = (IsAuthenticated,)
    
    @swagger_auto_schema(
        operation_description="Search articles by title, keywords, authors, and full text. Returns articles containing one or more specified words. If filters are specified, returned articles must satisfy the specified filters.",
        manual_parameters=[
            openapi.Parameter(
                name='query',
                in_=openapi.IN_PATH,
                type=openapi.TYPE_STRING,
                required=True,
                description='Search terms for title, keywords, authors, and full text.',
            ),
            openapi.Parameter(
                name='keywords',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description='Keywords to search in articles returned by the initial search.'
            ),
            openapi.Parameter(
                name='authors',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description='Authors to search in articles returned by the initial search.'
            ),
            openapi.Parameter(
                name='institutions',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description='Institutions to search in articles returned by the initial search.'
            ),
            openapi.Parameter(
                name='start_date',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                description='Start publication date (YYYY-MM-DD format).'
            ),
            openapi.Parameter(
                name='end_date',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
                description='End publication date (YYYY-MM-DD format).'
            ),
            openapi.Parameter(
                name='validated_only',
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_BOOLEAN,
                required=False,
                description='Return only validated articles (default: true).'
            ),
        ],
        responses={
            200: ArticleSearchResultSerializer(many=True),
            400: "Bad Request - Invalid parameters",
            500: "Internal Server Error"
        }
    )
    def get(self, request, query):
        # Validate query parameter
        if not query or not query.strip():
            return Response(
                {'error': 'Search query cannot be empty'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate date parameters if provided
        filters = request.GET.dict()
        start_date = filters.get('start_date')
        end_date = filters.get('end_date')
        
        if start_date and end_date:
            try:
                from datetime import datetime
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                if start > end:
                    return Response(
                        {'error': 'Start date must be before end date'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except ValueError:
                return Response(
                    {'error': 'Invalid date format. Use YYYY-MM-DD'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return super().get(request, query)
    
    def generate_q_expression(self, query, filters=None):
        # Base query with boost for title matches
        base_q = Q(
            "multi_match",
            query=query,
            type="best_fields",
            fields=[
                "titre^3",  # Boost title matches
                "resume^2",  # Boost abstract matches
                "text_integral",
                "auteurs.nom^2",  # Boost author matches
                "mot_cles.text^2",  # Boost keyword matches
            ], 
            fuzziness="AUTO",
            minimum_should_match="75%"
        )
        
        # Add filter for validated articles by default
        validated_only = filters.get('validated_only', 'true').lower() == 'true'
        if validated_only:
            base_q &= Q("term", is_validated=True)

        if filters:
            keywords = filters.get('keywords')
            authors = filters.get('authors')
            institutions = filters.get('institutions')
            start_date = filters.get('start_date')
            end_date = filters.get('end_date')

            if keywords:
                base_q &= Q(
                    "multi_match",
                    query=keywords,
                    type="phrase",
                    fields=["mot_cles.text"],
                    boost=2.0
                )
            if authors:
                base_q &= Q(
                    "multi_match",
                    query=authors,
                    type="phrase_prefix",
                    fields=["auteurs.nom"],
                    boost=1.5
                )
            if institutions:
                base_q &= Q(
                    "multi_match",
                    query=institutions,
                    type="phrase_prefix",
                    fields=["auteurs.institutions.nom"]
                )
            if start_date and end_date:
                base_q &= Q("range", date_de_publication={"gte": start_date, "lte": end_date})
            elif start_date:
                base_q &= Q("range", date_de_publication={"gte": start_date})
            elif end_date:
                base_q &= Q("range", date_de_publication={"lte": end_date})
        
        return base_q