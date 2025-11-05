from django.contrib import admin
from .models import (
    UserPreferences, Genre, Movie, 
    SearchHistory, UserMoviePreference, Review
)

@admin.register(UserPreferences)
class UserPreferencesAdmin(admin.ModelAdmin):
    list_display = ('user', 'min_rating', 'min_year', 'max_year')

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'tmdb_id')
    search_fields = ('name',)

@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ('title', 'rating', 'release_date')
    search_fields = ('title',)
    list_filter = ('genres',)

@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'query', 'created_at')
    list_filter = ('created_at',)

@admin.register(UserMoviePreference)
class UserMoviePreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'updated_at')

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie_title', 'rating', 'created_at', 'is_approved')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('movie_title', 'user__username')