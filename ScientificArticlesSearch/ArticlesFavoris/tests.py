from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from ArticlesFavoris.models import ArticleFavoris
from Articles.models import Article
from django.db import IntegrityError

User = get_user_model()


class ArticlesFavorisModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
            user_type="User"
        )
        
        cls.admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com", 
            password="adminpass123",
            user_type="Admin"
        )
        
        cls.validated_article = Article.objects.create(
            titre="Validated Article",
            resume="Test resume",
            url="http://example.com/article1",
            is_validated=True
        )
        
        cls.unvalidated_article = Article.objects.create(
            titre="Unvalidated Article", 
            resume="Test resume",
            url="http://example.com/article2",
            is_validated=False
        )
    
    def test_create_favorite_success(self):
        """Test creating a favorite successfully"""
        favorite = ArticleFavoris.objects.create(
            user=self.user,
            article=self.validated_article
        )
        self.assertEqual(favorite.user, self.user)
        self.assertEqual(favorite.article, self.validated_article)
        self.assertTrue(ArticleFavoris.objects.filter(user=self.user, article=self.validated_article).exists())
    
    def test_prevent_duplicate_favorites(self):
        """Test that duplicate favorites are prevented"""
        ArticleFavoris.objects.create(user=self.user, article=self.validated_article)
        
        with self.assertRaises(IntegrityError):
            ArticleFavoris.objects.create(user=self.user, article=self.validated_article)
    
    def test_string_representation(self):
        """Test string representation of ArticleFavoris"""
        favorite = ArticleFavoris.objects.create(user=self.user, article=self.validated_article)
        expected_str = f"{self.user.username} - {self.validated_article.titre[:50]}"
        self.assertEqual(str(favorite), expected_str)


class ArticlesFavorisApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
            user_type="User"
        )
        
        cls.admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="adminpass123", 
            user_type="Admin"
        )
        
        cls.validated_article1 = Article.objects.create(
            titre="Validated Article 1",
            resume="Resume 1",
            url="http://example.com/article1",
            is_validated=True
        )
        
        cls.validated_article2 = Article.objects.create(
            titre="Validated Article 2", 
            resume="Resume 2",
            url="http://example.com/article2",
            is_validated=True
        )
        
        cls.unvalidated_article = Article.objects.create(
            titre="Unvalidated Article",
            resume="Resume 3",
            url="http://example.com/article3", 
            is_validated=False
        )
        
        # Create some existing favorites
        ArticleFavoris.objects.create(user=cls.user, article=cls.validated_article1)
        ArticleFavoris.objects.create(user=cls.user, article=cls.validated_article2)
    
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_get_favorites_success(self):
        """Test retrieving user's favorites"""
        url = reverse('favoris-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
        # Check that article data is nested
        self.assertIn('article', response.data[0])
        self.assertIn('titre', response.data[0]['article'])
    
    def test_get_favorites_empty(self):
        """Test retrieving favorites when user has none"""
        # Create new user with no favorites
        new_user = User.objects.create_user(
            username="newuser",
            email="new@example.com",
            password="newpass123",
            user_type="User"
        )
        self.client.force_authenticate(user=new_user)
        
        url = reverse('favoris-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
    
    def test_add_favorite_success(self):
        """Test adding article to favorites successfully"""
        new_article = Article.objects.create(
            titre="New Article",
            resume="New resume",
            url="http://example.com/new",
            is_validated=True
        )
        
        url = reverse('favoris-list')
        data = {'article_id': new_article.id}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ArticleFavoris.objects.filter(user=self.user, article=new_article).exists())
        self.assertIn('message', response.data)
    
    def test_add_favorite_duplicate(self):
        """Test adding already favorited article"""
        url = reverse('favoris-list')
        data = {'article_id': self.validated_article1.id}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ArticleFavoris.objects.filter(user=self.user).count(), 2)  # No new favorite added
    
    def test_add_favorite_unvalidated_article(self):
        """Test adding unvalidated article to favorites"""
        url = reverse('favoris-list')
        data = {'article_id': self.unvalidated_article.id}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(ArticleFavoris.objects.filter(user=self.user, article=self.unvalidated_article).exists())
    
    def test_add_favorite_nonexistent_article(self):
        """Test adding nonexistent article to favorites"""
        url = reverse('favoris-list')
        data = {'article_id': 99999}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_admin_cannot_add_favorites(self):
        """Test that admin users cannot add favorites"""
        self.client.force_authenticate(user=self.admin_user)
        
        url = reverse('favoris-list')
        data = {'article_id': self.validated_article1.id}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_remove_favorite_success(self):
        """Test removing article from favorites"""
        url = reverse('favoris-detail', kwargs={'pk': self.validated_article1.id})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ArticleFavoris.objects.filter(user=self.user, article=self.validated_article1).exists())
        self.assertEqual(ArticleFavoris.objects.filter(user=self.user).count(), 1)  # One favorite remains
    
    def test_remove_favorite_not_found(self):
        """Test removing article not in favorites"""
        url = reverse('favoris-detail', kwargs={'pk': 99999})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(ArticleFavoris.objects.filter(user=self.user).count(), 2)  # No favorites removed
    
    def test_unauthenticated_access_denied(self):
        """Test that unauthenticated users cannot access favorites"""
        self.client.force_authenticate(user=None)
        
        url = reverse('favoris-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_update_method_not_allowed(self):
        """Test that PUT/PATCH methods are not allowed"""
        url = reverse('favoris-detail', kwargs={'pk': self.validated_article1.id})
        
        response = self.client.put(url, {})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        
        response = self.client.patch(url, {})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)