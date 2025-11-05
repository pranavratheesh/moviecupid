from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class UserPreferences(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    preferred_genres = models.CharField(max_length=500, blank=True)
    preferred_languages = models.CharField(max_length=500, blank=True)
    min_rating = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    min_year = models.IntegerField(default=1900)
    max_year = models.IntegerField(default=2024)
    runtime_preference = models.CharField(max_length=20, blank=True)
    mood_preference = models.CharField(max_length=50, blank=True)
    
    def __str__(self):
        return f"Preferences for {self.user.username}"

class Genre(models.Model):
    tmdb_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']

class Movie(models.Model):
    tmdb_id = models.IntegerField(unique=True)
    title = models.CharField(max_length=200)
    overview = models.TextField(blank=True)
    poster_url = models.URLField(max_length=500, blank=True)
    backdrop_url = models.URLField(max_length=500, blank=True)
    release_date = models.DateField(null=True, blank=True)
    rating = models.FloatField(default=0)
    runtime = models.IntegerField(default=0)
    popularity = models.FloatField(default=0)
    
    # Relationships
    genres = models.ManyToManyField(Genre, related_name='movies')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-popularity']

class SearchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='search_history')
    query = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Search histories'
    
    def __str__(self):
        return f"{self.user.username} searched: {self.query}"

class UserMoviePreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='movie_preferences')
    selected_genres = models.ManyToManyField(Genre, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Movie Preferences"

class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    movie_id = models.IntegerField()
    movie_title = models.CharField(max_length=200)
    rating = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(10)])
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_approved = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}'s review of {self.movie_title}"