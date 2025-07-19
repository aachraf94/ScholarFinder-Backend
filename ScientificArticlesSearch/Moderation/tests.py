from django.test import TestCase
from rest_framework.test import APIClient
from Authentication.models import User
from django.urls import reverse
from rest_framework import status
from Authentication.serializers import UserSerializer
from .models import ModerationAction
from unittest.mock import patch


class ModerationModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="secure-password",
            user_type="Admin"
        )
        cls.moderator = User.objects.create_user(
            username="moderator",
            email="mod@example.com",
            password="secure-password",
            user_type="Mod"
        )
    
    def test_moderation_action_creation(self):
        """Test creating moderation action"""
        action = ModerationAction.objects.create(
            moderator=self.admin,
            action_type='CREATE_MODERATOR',
            target_user=self.moderator,
            description='Created moderator account'
        )
        
        self.assertEqual(action.moderator, self.admin)
        self.assertEqual(action.action_type, 'CREATE_MODERATOR')
        self.assertEqual(action.target_user, self.moderator)
        self.assertIn('admin', str(action))


class ModerationApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="secure-password",
            user_type="Admin",
            first_name="Admin",
            last_name="User"
        )
        cls.moderator = User.objects.create_user(
            username="moderator",
            email="mod@example.com",
            password="secure-password",
            user_type="Mod",
            first_name="Mod",
            last_name="User"
        )
        cls.regular_user = User.objects.create_user(
            username="user",
            email="user@example.com",
            password="secure-password",
            user_type="User"
        )
        
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
    
    def test_get_moderators_list(self):
        """Test retrieving moderators list"""
        url = reverse('moderation-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['username'], 'moderator')
    
    @patch('Moderation.utils.send_moderator_account_create_email')
    def test_create_moderator_successfully(self, mock_send_email):
        """Test creating moderator successfully"""
        url = reverse('moderation-list')
        data = {
            'email': "newmod@example.com",
            'username': "newmoderator",
            'password': "securepassword123",
            'first_name': "New",
            'last_name': "Moderator",
        }
        
        initial_count = User.objects.filter(user_type='Mod').count()
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.filter(user_type='Mod').count(), initial_count + 1)
        
        new_moderator = User.objects.get(username='newmoderator')
        self.assertEqual(new_moderator.email, 'newmod@example.com')
        self.assertEqual(new_moderator.user_type, 'Mod')
        
        # Check moderation action was logged
        self.assertTrue(ModerationAction.objects.filter(
            action_type='CREATE_MODERATOR',
            target_user=new_moderator
        ).exists())
        
        # Check email was sent
        mock_send_email.assert_called_once()

    def test_create_moderator_missing_fields(self):
        """Test creating moderator with missing fields"""
        url = reverse('moderation-list')
        data = {
            'email': "newmod@example.com",
            'username': "newmoderator",
            # Missing password, first_name, last_name
        }
        
        initial_count = User.objects.filter(user_type='Mod').count()
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.filter(user_type='Mod').count(), initial_count)
        self.assertIn('error', response.data)
    
    def test_create_moderator_invalid_email(self):
        """Test creating moderator with invalid email"""
        url = reverse('moderation-list')
        data = {
            'email': "invalid-email",
            'username': "newmoderator",
            'password': "securepassword123",
            'first_name': "New",
            'last_name': "Moderator",
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_create_moderator_weak_password(self):
        """Test creating moderator with weak password"""
        url = reverse('moderation-list')
        data = {
            'email': "newmod@example.com",
            'username': "newmoderator",
            'password': "123",  # Too short
            'first_name': "New",
            'last_name': "Moderator",
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Password must be at least 8 characters', response.data['error'])
    
    def test_create_moderator_existing_username(self):
        """Test creating moderator with existing username"""
        url = reverse('moderation-list')
        data = {
            'email': "newmod@example.com",
            'username': "moderator",  # Already exists
            'password': "securepassword123",
            'first_name': "New",
            'last_name': "Moderator",
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username already exists', response.data['error'])
    
    def test_update_moderator_successfully(self):
        """Test updating moderator successfully"""
        url = reverse('moderation-detail', args=[self.moderator.id])
        data = {
            'first_name': "Updated",
            'last_name': "Name",
            'email': "updated@example.com",
        }
        
        response = self.client.put(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.moderator.refresh_from_db()
        self.assertEqual(self.moderator.first_name, "Updated")
        self.assertEqual(self.moderator.last_name, "Name")
        self.assertEqual(self.moderator.email, "updated@example.com")
        
        # Check moderation action was logged
        self.assertTrue(ModerationAction.objects.filter(
            action_type='UPDATE_MODERATOR',
            target_user=self.moderator
        ).exists())
    
    def test_delete_moderator_by_ids_successfully(self):
        """Test deleting moderators by IDs"""
        url = reverse('moderation-delete_by_ids')
        data = {
            "moderators_ids": [self.moderator.id]
        }
        
        initial_count = User.objects.filter(user_type='Mod').count()
        response = self.client.delete(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(User.objects.filter(user_type='Mod').count(), initial_count - 1)
        
        # Check moderation action was logged
        self.assertTrue(ModerationAction.objects.filter(
            action_type='DELETE_MODERATOR',
            target_user_id=self.moderator.id
        ).exists())
    
    def test_delete_moderator_invalid_ids(self):
        """Test deleting moderators with invalid IDs"""
        url = reverse('moderation-delete_by_ids')
        data = {
            "moderators_ids": ["invalid", "ids"]
        }
        
        response = self.client.delete(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('must be integers', response.data['error'])
    
    def test_get_moderation_actions(self):
        """Test retrieving moderation actions"""
        # Create a moderation action
        ModerationAction.objects.create(
            moderator=self.admin,
            action_type='CREATE_MODERATOR',
            target_user=self.moderator,
            description='Test action'
        )
        
        url = reverse('moderation-moderation_actions')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(len(response.data['results']) >= 1)
        self.assertEqual(response.data['results'][0]['action_type'], 'CREATE_MODERATOR')
    
    def test_non_admin_access_denied(self):
        """Test that non-admin users cannot access moderation endpoints"""
        self.client.force_authenticate(user=self.regular_user)
        
        url = reverse('moderation-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_access_denied(self):
        """Test that unauthenticated users cannot access moderation endpoints"""
        self.client.force_authenticate(user=None)
        
        url = reverse('moderation-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
