from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from Articles.models import Article, Auteur, Institution, MotCle
from .models import SearchAnalytics, PopularSearch
from unittest.mock import patch, MagicMock

User = get_user_model()


class SearchAnalyticsModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123"
        )
    
    def test_search_analytics_creation(self):
        """Test creating search analytics"""
        analytics = SearchAnalytics.objects.create(
            user=self.user,
            query="machine learning",
            filters='{"authors": "John Doe"}',
            results_count=5
        )
        
        self.assertEqual(analytics.user, self.user)
        self.assertEqual(analytics.query, "machine learning")
        self.assertEqual(analytics.results_count, 5)
        self.assertIn("testuser", str(analytics))
    
    def test_popular_search_creation(self):
        """Test creating popular search"""
        popular = PopularSearch.objects.create(
            query="artificial intelligence",
            search_count=10
        )
        
        self.assertEqual(popular.query, "artificial intelligence")
        self.assertEqual(popular.search_count, 10)
        self.assertIn("artificial intelligence", str(popular))


class SearchViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123"
        )
        
        # Create test data
        cls.institution = Institution.objects.create(nom="Test University")
        cls.author = Auteur.objects.create(nom="John Doe")
        cls.author.institutions.add(cls.institution)
        cls.keyword = MotCle.objects.create(text="machine learning")
        
        cls.article = Article.objects.create(
            titre="Test Machine Learning Article",
            resume="This is a test article about machine learning",
            text_integral="Full text content about machine learning algorithms",
            url="http://example.com/article1",
            is_validated=True
        )
        cls.article.auteurs.add(cls.author)
        cls.article.mot_cles.add(cls.keyword)
    
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    @patch('Articles.documents.ArticleDocument.search')
    def test_search_success(self, mock_search):
        """Test successful search"""
        # Mock Elasticsearch response
        mock_response = MagicMock()
        mock_response.hits.total.value = 1
        mock_response.__iter__ = lambda x: iter([self.article])
        mock_search.return_value.query.return_value.execute.return_value = mock_response
        
        url = reverse('search-articles', kwargs={'query': 'machine learning'})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
    
    def test_search_empty_query(self):
        """Test search with empty query"""
        url = reverse('search-articles', kwargs={'query': ''})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_search_invalid_date_format(self):
        """Test search with invalid date format"""
        url = reverse('search-articles', kwargs={'query': 'test'})
        response = self.client.get(url, {'start_date': 'invalid-date'})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_search_start_date_after_end_date(self):
        """Test search with start date after end date"""
        url = reverse('search-articles', kwargs={'query': 'test'})
        response = self.client.get(url, {
            'start_date': '2023-12-31',
            'end_date': '2023-01-01'
        })
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    @patch('Articles.documents.ArticleDocument.search')
    def test_search_with_filters(self, mock_search):
        """Test search with filters"""
        mock_response = MagicMock()
        mock_response.hits.total.value = 1
        mock_response.__iter__ = lambda x: iter([self.article])
        mock_search.return_value.query.return_value.execute.return_value = mock_response
        
        url = reverse('search-articles', kwargs={'query': 'machine learning'})
        response = self.client.get(url, {
            'authors': 'John Doe',
            'keywords': 'machine learning',
            'start_date': '2020-01-01',
            'end_date': '2024-12-31'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_search_analytics_creation(self):
        """Test that search analytics are created"""
        initial_count = SearchAnalytics.objects.count()
        
        with patch('Articles.documents.ArticleDocument.search') as mock_search:
            mock_response = MagicMock()
            mock_response.hits.total.value = 1
            mock_response.__iter__ = lambda x: iter([self.article])
            mock_search.return_value.query.return_value.execute.return_value = mock_response
            
            url = reverse('search-articles', kwargs={'query': 'test query'})
            response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(SearchAnalytics.objects.count(), initial_count + 1)
        
        analytics = SearchAnalytics.objects.last()
        self.assertEqual(analytics.user, self.user)
        self.assertEqual(analytics.query, 'test query')
    
    def test_search_unauthenticated(self):
        """Test search without authentication"""
        self.client.force_authenticate(user=None)
        url = reverse('search-articles', kwargs={'query': 'test'})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    @patch('Articles.documents.ArticleDocument.search')
    def test_search_caching(self, mock_search):
        """Test that search results are cached"""
        mock_response = MagicMock()
        mock_response.hits.total.value = 1
        mock_response.__iter__ = lambda x: iter([self.article])
        mock_search.return_value.query.return_value.execute.return_value = mock_response
        
        url = reverse('search-articles', kwargs={'query': 'cached query'})
        
        # First request
        response1 = self.client.get(url)
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        
        # Second request should use cache
        response2 = self.client.get(url)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        
        # Elasticsearch should only be called once due to caching
        self.assertEqual(mock_search.call_count, 1)


class SearchSerializerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.institution = Institution.objects.create(nom="Test University")
        cls.author = Auteur.objects.create(nom="John Doe")
        cls.author.institutions.add(cls.institution)
        cls.keyword = MotCle.objects.create(text="machine learning")
        
        cls.article = Article.objects.create(
            titre="Test Article",
            resume="This is a test article",
            text_integral="Full text content",
            url="http://example.com/article1",
            is_validated=True,
            date_de_publication="2023-01-01"
        )
        cls.article.auteurs.add(cls.author)
        cls.article.mot_cles.add(cls.keyword)
    
    def test_article_search_serializer(self):
        """Test ArticleSearchResultSerializer"""
        from .serializers import ArticleSearchResultSerializer
        
        serializer = ArticleSearchResultSerializer(self.article)
        data = serializer.data
        
        self.assertEqual(data['id'], self.article.id)
        self.assertEqual(data['titre'], self.article.titre)
        self.assertEqual(data['publication_year'], 2023)
        self.assertIn('excerpt', data)
        self.assertEqual(len(data['auteurs']), 1)
        self.assertEqual(len(data['mot_cles']), 1)
