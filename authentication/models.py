from django.db import models
from django.contrib.auth.models import User
import uuid
from django.utils import timezone

class UserProfile(models.Model):
    USER_TYPE_CHOICES = (
        ('viewer', 'Viewer'),
        ('critic', 'Critic'),
        ('moderator', 'Moderator'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='viewer')
    email_verified = models.BooleanField(default=False)
    verification_token = models.UUIDField(default=uuid.uuid4, editable=False)
    verification_sent_at = models.DateTimeField(null=True, blank=True)
    
    # Profile fields
    bio = models.TextField(max_length=500, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    
    # For Critics
    critic_verified = models.BooleanField(default=False)
    publication = models.CharField(max_length=100, blank=True)
    
    # For Moderators
    can_manage_content = models.BooleanField(default=False)
    can_manage_users = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} ({self.get_user_type_display()})"
    
    def is_viewer(self):
        return self.user_type == 'viewer'
    
    def is_critic(self):
        return self.user_type == 'critic'
    
    def is_moderator(self):
        return self.user_type == 'moderator'
    
    def is_verified(self):
        return self.email_verified

class EmailVerification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    
    def is_expired(self):
        return (timezone.now() - self.created_at).days > 1  # 1 day expiry
    
    def __str__(self):
        return f"Verification for {self.user.username}"