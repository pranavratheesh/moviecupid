from django.urls import path
from . import views
from authentication.views import register, login_view, logout_view, profile
from .askcupid_views import askcupid_chat,test_groq  # Only import the chat API function
# Remove the duplicate import of askcupid_chat_page from askcupid_views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('search/', views.search_movies, name='search_movies'),
    path('movie/<int:movie_id>/', views.MovieDetailView.as_view(), name='movie_detail'),
    path('genre/<int:genre_id>/', views.genre_movies, name='genre_movies'),
    path('watchlist/add/<int:movie_id>/', views.watchlist_add, name='watchlist_add'),
    path('watchlist/remove/<int:movie_id>/', views.watchlist_remove, name='watchlist_remove'),
    
    # New URLs for personalized recommendations
    path('preferences/', views.preferences_view, name='preferences'),
    path('for-you/', views.for_you_view, name='for_you'),

    # Authentication URLs
    path('register/', register, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('profile/', profile, name='profile'),

    # Chatbot URLs
    path('askcupid/', views.askcupid_chat_page, name='askcupid_page'),  # From movies/views.py
    path('askcupid/chat/', askcupid_chat, name='askcupid_chat'),
    path('test-groq/',test_groq, name='test_groq'),  # From askcupid_views.py
    path('clear-recent/', views.clear_recent_searches, name='clear_recent_searches'),
     path('buzz/', views.BuzzView.as_view(), name='buzz'),
]