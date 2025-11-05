from django.shortcuts import render, redirect
from django.views import View
import requests
import json
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.core.cache import cache
from django.http import JsonResponse
import random


# Import models from models.py
from .models import UserPreferences

class HomeView(View):
    """Display homepage with real TMDB data"""
    
    def get_tmdb_trending_buzz(self):
        """Get trending movies from TMDB - Super easy!"""
        url = "https://api.themoviedb.org/3/trending/movie/week"
        
        params = {
            'api_key': settings.TMDB_API_KEY,
            'language': 'en-US',
            'page': 1
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                movies = data.get('results', [])[:8]  # Top 8 trending
                
                buzz_items = []
                for movie in movies:
                    buzz_items.append({
                        'id': movie.get('id'),
                        'title': movie.get('title'),
                        'description': f"🔥 Trending with {movie.get('vote_count', 0)} votes",
                        'rating': movie.get('vote_average', 0),
                        'poster_url': f"https://image.tmdb.org/t/p/w500{movie.get('poster_path', '')}" if movie.get('poster_path') else '',
                        'backdrop_url': f"https://image.tmdb.org/t/p/w780{movie.get('backdrop_path', '')}" if movie.get('backdrop_path') else '',
                        'release_date': movie.get('release_date', ''),
                        'popularity': movie.get('popularity', 0),
                        'vote_count': movie.get('vote_count', 0),
                        'overview': movie.get('overview', '')[:150] + '...' if movie.get('overview') else 'No description available'
                    })
                
                print(f"✅ Fetched {len(buzz_items)} trending movies")
                return buzz_items
            else:
                print(f"❌ TMDB API error: {response.status_code}")
        
        except Exception as e:
            print(f"❌ Error fetching TMDB trending: {e}")
        
        return []
    
    def get(self, request):
        try:
            # Fetch data from TMDB API
            featured_movies = self.get_popular_movies()
            now_playing = self.get_now_playing()
            upcoming_movies = self.get_upcoming_movies()
            genres = self.get_genres()
            
            # Get recent searches from session
            recent_searches = request.session.get('recent_searches', [])[-6:]  # Last 6 items
            print(f"🏠 Homepage - Recent searches count: {len(recent_searches)}")
            
            # Get trending buzz
            trending_buzz = self.get_tmdb_trending_buzz()
            print(f"🔥 Trending buzz count: {len(trending_buzz)}")
            
            context = {
                'featured_movies': featured_movies,
                'now_playing_movies': now_playing,
                'upcoming_movies': upcoming_movies,
                'genres': genres,
                'recent_searches': recent_searches,  # Add recent searches to context
                'trending_buzz': trending_buzz,  # Add trending buzz to context
            }
            
            # Add For You section for logged-in users
            if request.user.is_authenticated:
                try:
                    preferences = UserPreferences.objects.get(user=request.user)
                    context['for_you_movies'] = get_personalized_recommendations(preferences)[:8]  # Show 8 movies
                except UserPreferences.DoesNotExist:
                    context['for_you_movies'] = []
            
            return render(request, 'movies/home.html', context)
            
        except Exception as e:
            print(f"❌ Error in homepage: {e}")
            context = {
                'featured_movies': [],
                'now_playing_movies': [],
                'upcoming_movies': [],
                'genres': [],
                'recent_searches': [],  # Empty recent searches on error
                'trending_buzz': [],   # Empty trending buzz on error
            }
            return render(request, 'movies/home.html', context)
        

    
    
    def get_popular_movies(self):
        """Fetch popular movies from TMDB API"""
        cache_key = "popular_movies"
        cached = cache.get(cache_key)
        if cached:
            return cached
            
        try:
            url = "https://api.themoviedb.org/3/movie/popular"
            params = {
                'api_key': settings.TMDB_API_KEY,
                'language': 'en-US',
                'page': 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                movies = data.get('results', [])[:12]
                
                for movie in movies:
                    if movie.get('poster_path'):
                        movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                    else:
                        movie['poster_url'] = None
                    
                    # Use consistent field names
                    movie['rating'] = movie.get('vote_average', 0)
                    movie['vote_count'] = movie.get('vote_count', 0)
                    
                    # Get genre names if available
                    if 'genre_ids' in movie:
                        movie['genre_names'] = self.get_genre_names(movie['genre_ids'])
                
                cache.set(cache_key, movies, 600)
                return movies
            else:
                print(f"TMDB API error: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"Error fetching popular movies: {e}")
            return []
    
    def get_now_playing(self):
        """Fetch now playing movies with guaranteed Indian content"""
        cache_key = "now_playing_guaranteed_indian"
        cached = cache.get(cache_key)
        if cached:
            return cached
            
        try:
            all_movies = []
            indian_languages = ['hi', 'ta', 'ml', 'te', 'kn', 'bn']
            
            # 1. Try to get actual now playing from India region
            try:
                url = "https://api.themoviedb.org/3/movie/now_playing"
                params = {
                    'api_key': settings.TMDB_API_KEY,
                    'language': 'en-US',
                    'region': 'IN',
                    'page': 1
                }
                
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    indian_theater_movies = data.get('results', [])
                    
                    for movie in indian_theater_movies:
                        if movie.get('poster_path'):
                            movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                        else:
                            movie['poster_url'] = None
                        
                        movie['rating'] = movie.get('vote_average', 0)
                        movie['vote_count'] = movie.get('vote_count', 0)
                        movie['language'] = self.get_language_name(movie.get('original_language', 'en'))
                        movie['is_indian'] = movie.get('original_language') in indian_languages
                        movie['in_theaters'] = True
                        
                        all_movies.append(movie)
                    
                    print(f"✅ Found {len(indian_theater_movies)} movies in Indian theaters")
                    
            except Exception as e:
                print(f"Error fetching Indian theater movies: {e}")
            
            # 2. Get popular Indian movies as fallback (if not enough in theaters)
            if len([m for m in all_movies if m.get('is_indian')]) < 6:
                try:
                    for lang_code in indian_languages:
                        url = "https://api.themoviedb.org/3/discover/movie"
                        params = {
                            'api_key': settings.TMDB_API_KEY,
                            'language': 'en-US',
                            'with_original_language': lang_code,
                            'sort_by': 'popularity.desc',
                            'primary_release_date.gte': '2023-01-01',  # Last 2 years
                            'page': 1
                        }
                        
                        response = requests.get(url, params=params, timeout=10)
                        
                        if response.status_code == 200:
                            data = response.json()
                            popular_movies = data.get('results', [])[:4]  # Top 4 per language
                            
                            for movie in popular_movies:
                                # Only add if it has a poster and decent popularity
                                if movie.get('poster_path') and movie.get('popularity', 0) > 2.0:
                                    if movie.get('poster_path'):
                                        movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                                    else:
                                        movie['poster_url'] = None
                                    
                                    movie['rating'] = movie.get('vote_average', 0)
                                    movie['vote_count'] = movie.get('vote_count', 0)
                                    movie['language'] = self.get_language_name(lang_code)
                                    movie['is_indian'] = True
                                    movie['in_theaters'] = False  # Mark as not currently in theaters
                                    
                                    # Add if not duplicate
                                    if not any(m['id'] == movie['id'] for m in all_movies):
                                        all_movies.append(movie)
                            
                            print(f"✅ Added popular {self.get_language_name(lang_code)} movies")
                            
                except Exception as e:
                    print(f"Error fetching popular Indian movies: {e}")
            
            # 3. Add some international hits
            try:
                url = "https://api.themoviedb.org/3/movie/now_playing"
                params = {
                    'api_key': settings.TMDB_API_KEY,
                    'language': 'en-US',
                    'page': 1
                }
                
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    international_movies = data.get('results', [])[:6]  # Top 6 international
                    
                    for movie in international_movies:
                        if movie.get('poster_path'):
                            movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                        else:
                            movie['poster_url'] = None
                        
                        movie['rating'] = movie.get('vote_average', 0)
                        movie['vote_count'] = movie.get('vote_count', 0)
                        movie['language'] = self.get_language_name(movie.get('original_language', 'en'))
                        movie['is_indian'] = False
                        movie['in_theaters'] = True
                        
                        # Add if not duplicate and not Indian
                        if (not any(m['id'] == movie['id'] for m in all_movies) and 
                            not movie.get('is_indian')):
                            all_movies.append(movie)
                    
                    print(f"✅ Added {len(international_movies)} international movies")
                    
            except Exception as e:
                print(f"Error fetching international movies: {e}")
            
            # Final processing
            all_movies.sort(key=lambda x: (
                x.get('in_theaters', False),  # Movies in theaters first
                x.get('popularity', 0)        # Then by popularity
            ), reverse=True)
            
            # Take top 12
            final_movies = all_movies[:12]
            
            # Print debug info
            indian_count = len([m for m in final_movies if m.get('is_indian')])
            theater_count = len([m for m in final_movies if m.get('in_theaters')])
            print(f"🎬 Final: {indian_count} Indian movies, {theater_count} in theaters, {len(final_movies)} total")
            
            cache.set(cache_key, final_movies, 3600)
            return final_movies
            
        except Exception as e:
            print(f"Error in get_now_playing: {e}")
            return []
    
    def get_language_name(self, code):
        """Convert language code to full name"""
        language_map = {
            'en': 'English',
            'hi': 'Hindi',
            'ta': 'Tamil', 
            'ml': 'Malayalam',
            'te': 'Telugu',
            'kn': 'Kannada',
            'bn': 'Bengali',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'ja': 'Japanese',
            'ko': 'Korean',
            'zh': 'Chinese',
            'ru': 'Russian',
            'ar': 'Arabic',
            'it': 'Italian',
            'pt': 'Portuguese',
            'tr': 'Turkish',
            'pl': 'Polish',
            'nl': 'Dutch',
            'sv': 'Swedish',
            'da': 'Danish',
            'no': 'Norwegian',
            'fi': 'Finnish',
            'cs': 'Czech',
            'hu': 'Hungarian',
            'ro': 'Romanian',
            'uk': 'Ukrainian',
            'th': 'Thai',
            'vi': 'Vietnamese',
            'id': 'Indonesian',
            'ms': 'Malay',
            'fil': 'Filipino',
            'he': 'Hebrew',
            'el': 'Greek'
        }
        return language_map.get(code, code.upper())
    
    def get_upcoming_movies(self):
        """Fetch upcoming movies from TMDB API"""
        cache_key = "upcoming_movies"
        cached = cache.get(cache_key)
        if cached:
            return cached
            
        try:
            url = "https://api.themoviedb.org/3/movie/upcoming"
            params = {
                'api_key': settings.TMDB_API_KEY,
                'language': 'en-US',
                'page': 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                movies = data.get('results', [])[:10]
                
                for movie in movies:
                    if movie.get('poster_path'):
                        movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                    else:
                        movie['poster_url'] = None
                    
                    movie['rating'] = movie.get('vote_average', 0)
                    movie['vote_count'] = movie.get('vote_count', 0)
                
                cache.set(cache_key, movies, 600)
                return movies
            else:
                return []
                
        except Exception as e:
            print(f"Error fetching upcoming movies: {e}")
            return []
    
    def get_genres(self):
        """Get all movie genres"""
        cache_key = "movie_genres"
        cached = cache.get(cache_key)
        if cached:
            return cached
            
        try:
            url = "https://api.themoviedb.org/3/genre/movie/list"
            params = {
                'api_key': settings.TMDB_API_KEY,
                'language': 'en-US'
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                genres = data.get('genres', [])
                cache.set(cache_key, genres, 3600)
                return genres
            return []
            
        except Exception as e:
            print(f"Error fetching genres: {e}")
            return []
    
    def get_genre_names(self, genre_ids):
        """Get genre names from genre IDs"""
        try:
            genres = self.get_genres()
            genre_dict = {genre['id']: genre['name'] for genre in genres}
            return [genre_dict.get(genre_id, '') for genre_id in genre_ids if genre_id in genre_dict]
        except Exception as e:
            print(f"Error getting genre names: {e}")
            return []

# FIXED: Preferences View - Now redirects to home after saving
@login_required
def preferences_view(request):
    """Display and handle user preference selection"""
    
    # Get or create user preferences
    preferences, created = UserPreferences.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Save preferences from form
        preferences.preferred_genres = request.POST.get('genres', '')
        preferences.preferred_languages = request.POST.get('languages', '')
        preferences.min_rating = float(request.POST.get('min_rating', 0))
        preferences.min_year = int(request.POST.get('min_year', 1900))
        preferences.max_year = int(request.POST.get('max_year', 2024))
        preferences.runtime_preference = request.POST.get('runtime', '')
        preferences.mood_preference = request.POST.get('mood', '')
        
        preferences.save()
        
        messages.success(request, 'Your preferences have been saved! Loading personalized recommendations...')
        
        # FIX: Redirect to HOME instead of 'for_you'
        return redirect('home')  # This should point to your home URL name
    
    # Get available options for the form
    context = {
        'preferences': preferences,
        'genres': HomeView().get_genres(),
        'languages': [
            ('en', 'English'), ('hi', 'Hindi'), ('ta', 'Tamil'), ('ml', 'Malayalam'),
            ('te', 'Telugu'), ('kn', 'Kannada'), ('bn', 'Bengali'), ('ko', 'Korean'),
            ('ja', 'Japanese'), ('fr', 'French'), ('es', 'Spanish'), ('de', 'German')
        ],
        'runtime_options': [
            ('short', 'Short (< 90 mins)'),
            ('medium', 'Medium (90-150 mins)'), 
            ('long', 'Long (> 150 mins)'),
            ('any', 'Any Duration')
        ],
        'mood_options': [
            ('feel-good', 'Feel Good'),
            ('action-packed', 'Action Packed'),
            ('thought-provoking', 'Thought Provoking'),
            ('romantic', 'Romantic'),
            ('dark', 'Dark & Gritty'),
            ('funny', 'Funny & Lighthearted'),
            ('suspenseful', 'Suspenseful'),
            ('inspiring', 'Inspiring')
        ]
    }
    
    return render(request, 'movies/preferences.html', context)

@login_required
def for_you_view(request):
    """Display personalized movie recommendations based on user preferences"""
    
    try:
        preferences = UserPreferences.objects.get(user=request.user)
        recommended_movies = get_personalized_recommendations(preferences)
        
    except UserPreferences.DoesNotExist:
        # If no preferences set, redirect to preferences page
        messages.info(request, 'Please set your preferences to get personalized recommendations')
        return redirect('preferences')
    
    context = {
        'recommended_movies': recommended_movies,
        'has_preferences': True
    }
    
    return render(request, 'movies/for_you.html', context)

def get_personalized_recommendations(preferences):
    """Generate personalized movie recommendations based on user preferences"""
    
    try:
        # Build discover URL based on preferences
        url = "https://api.themoviedb.org/3/discover/movie"
        params = {
            'api_key': settings.TMDB_API_KEY,
            'language': 'en-US',
            'sort_by': 'popularity.desc',
            'page': 1,
            'vote_average.gte': preferences.min_rating,
            'primary_release_date.gte': f'{preferences.min_year}-01-01',
            'primary_release_date.lte': f'{preferences.max_year}-12-31',
        }
        
        # Add genres if specified
        if preferences.preferred_genres:
            # Convert comma-separated genre IDs to TMDB format
            genre_ids = preferences.preferred_genres.split(',')
            if genre_ids:
                params['with_genres'] = ','.join(genre_ids)
        
        # Add languages if specified
        if preferences.preferred_languages:
            # Take first language for simplicity, or handle multiple
            languages = preferences.preferred_languages.split(',')
            if languages:
                params['with_original_language'] = languages[0]
        
        # Add runtime filters
        if preferences.runtime_preference == 'short':
            params['with_runtime.lte'] = 90
        elif preferences.runtime_preference == 'medium':
            params['with_runtime.gte'] = 90
            params['with_runtime.lte'] = 150
        elif preferences.runtime_preference == 'long':
            params['with_runtime.gte'] = 150
        
        print(f"🔍 Fetching recommendations with params: {params}")
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            movies = data.get('results', [])[:20]  # Get top 20
            
            # Process movies
            for movie in movies:
                if movie.get('poster_path'):
                    movie['poster_url'] = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
                else:
                    movie['poster_url'] = None
                
                movie['rating'] = movie.get('vote_average', 0)
                movie['vote_count'] = movie.get('vote_count', 0)
                
                # Add language name
                movie['language'] = HomeView().get_language_name(movie.get('original_language', 'en'))
            
            print(f"✅ Found {len(movies)} personalized recommendations")
            return movies
        else:
            print(f"❌ TMDB API error: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"❌ Error generating recommendations: {e}")
        return []

# TMDB Utility Functions for OTT Links
def get_movie_ott_links(movie_id):
    """
    Get OTT/streaming provider links for a movie with enhanced debugging
    """
    try:
        print(f"🎬 Fetching OTT links for movie ID: {movie_id}")
        
        # Get watch providers for the movie
        url = f"https://api.themoviedb.org/3/movie/{movie_id}/watch/providers"
        headers = {
            "Authorization": f"Bearer {settings.TMDB_API_KEY}",
            "accept": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        print(f"🔍 TMDB API Response Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ TMDB API Error: {response.status_code} - {response.text}")
            return get_fallback_ott_links(movie_id)
            
        data = response.json()
        
        # Get results for India (IN) or US
        providers_data = data.get('results', {})
        print(f"🌍 Available countries: {list(providers_data.keys())}")
        
        # Priority: IN -> US -> Any available
        country_codes = ['IN', 'US', 'GB', 'CA', 'AU']
        
        for country_code in country_codes:
            if country_code in providers_data:
                country_providers = providers_data[country_code]
                print(f"✅ Found providers for {country_code}")
                
                ott_data = {
                    'flatrate': country_providers.get('flatrate', []),
                    'rent': country_providers.get('rent', []),
                    'buy': country_providers.get('buy', []),
                    'country': country_code
                }
                
                # Log provider counts
                flatrate_count = len(ott_data['flatrate'])
                rent_count = len(ott_data['rent'])
                buy_count = len(ott_data['buy'])
                
                print(f"📊 {country_code} - Flatrate: {flatrate_count}, Rent: {rent_count}, Buy: {buy_count}")
                
                # Only return if we have at least some providers
                if flatrate_count > 0 or rent_count > 0 or buy_count > 0:
                    print(f"🎯 Returning OTT data for {country_code}")
                    return ott_data
        
        print("❌ No OTT providers found for any supported country")
        return get_fallback_ott_links(movie_id)
        
    except Exception as e:
        print(f"❌ Error fetching OTT links: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return get_fallback_ott_links(movie_id)

def get_fallback_ott_links(movie_id):
    """
    Provide fallback OTT information when TMDB data is unavailable
    """
    print(f"🔄 Using fallback OTT data for movie {movie_id}")
    
    # Fallback OTT data for popular movies
    fallback_ott_data = {
        '820525': {  # Extraction 2
            'flatrate': [
                {
                    'provider_name': 'Netflix', 
                    'logo_path': '/t2yyOv40HZeVlLjYsCsPHnWLk4W.jpg'
                }
            ],
            'country': 'IN'
        },
        '76600': {   # Avatar: The Way of Water
            'flatrate': [
                {
                    'provider_name': 'Disney+', 
                    'logo_path': '/7rwgEs15tFwyR9NPQ5vpzxTj19Q.jpg'
                }
            ],
            'buy': [
                {
                    'provider_name': 'Google Play', 
                    'logo_path': '/peURlLlr8jggOwK53fJ5wdQl05y.jpg'
                }
            ],
            'country': 'IN'
        },
        '569094': {  # Spider-Man: Across the Spider-Verse
            'flatrate': [
                {
                    'provider_name': 'Netflix', 
                    'logo_path': '/t2yyOv40HZeVlLjYsCsPHnWLk4W.jpg'
                }
            ],
            'country': 'IN'
        },
        '667538': {  # Transformers: Rise of the Beasts
            'rent': [
                {
                    'provider_name': 'Google Play', 
                    'logo_path': '/peURlLlr8jggOwK53fJ5wdQl05y.jpg'
                },
                {
                    'provider_name': 'YouTube', 
                    'logo_path': '/y5u21jfUWPT5SNX2rRG1ZZ3gX2G.jpg'
                }
            ],
            'buy': [
                {
                    'provider_name': 'Apple TV', 
                    'logo_path': '/peURlLlr8jggOwK53fJ5wdQl05y.jpg'
                }
            ],
            'country': 'IN'
        },
        '502356': {  # The Super Mario Bros. Movie
            'flatrate': [
                {
                    'provider_name': 'Netflix', 
                    'logo_path': '/t2yyOv40HZeVlLjYsCsPHnWLk4W.jpg'
                }
            ],
            'rent': [
                {
                    'provider_name': 'Google Play', 
                    'logo_path': '/peURlLlr8jggOwK53fJ5wdQl05y.jpg'
                }
            ],
            'country': 'IN'
        }
    }
    
    return fallback_ott_data.get(str(movie_id))

def save_recent_search(request, movies):
    """Save recent search results to session"""
    if 'recent_searches' not in request.session:
        request.session['recent_searches'] = []
    
    current_recent = request.session['recent_searches']
    
    # Add new movies that aren't already in recent searches
    for movie in movies:
        # Check if movie already exists in recent searches
        movie_exists = any(m.get('id') == movie['id'] for m in current_recent)
        
        if not movie_exists:
            # Add basic movie info to avoid session size issues
            movie_data = {
                'id': movie['id'],
                'title': movie.get('title', ''),
                'poster_url': movie.get('poster_url', ''),
                'release_date': movie.get('release_date', ''),
                'rating': movie.get('rating', 0)
            }
            current_recent.insert(0, movie_data)  # Add to beginning
    
    # Keep only last 12 searches and remove duplicates
    unique_recent = []
    seen_ids = set()
    
    for movie in current_recent:
        if movie['id'] not in seen_ids:
            seen_ids.add(movie['id'])
            unique_recent.append(movie)
    
    request.session['recent_searches'] = unique_recent[:12]
    request.session.modified = True
    print(f"💾 Saved {len(unique_recent[:12])} movies to recent searches")

def search_movies(request):
    """Search for movies"""
    query = request.GET.get('q', '').strip()
    movies = []
    
    print(f"🔍 Searching for: '{query}'")
    
    if len(query) < 2:
        context = {
            'movies': movies,
            'query': query,
            'error': 'Please enter at least 2 characters to search.'
        }
        return render(request, 'movies/search_results.html', context)
    
    try:
        cache_key = f"search_{query.lower()}"
        cached_results = cache.get(cache_key)
        
        if cached_results:
            movies = cached_results
            print(f"✅ Found {len(movies)} cached results for '{query}'")
        else:
            url = "https://api.themoviedb.org/3/search/movie"
            params = {
                'api_key': settings.TMDB_API_KEY,
                'language': 'en-US',
                'query': query,
                'page': 1,
                'include_adult': False
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                search_results = data.get('results', [])
                
                print(f"✅ TMDB API returned {len(search_results)} results for '{query}'")
                
                for movie_data in search_results:
                    movie_obj = {
                        'id': movie_data['id'],
                        'title': movie_data.get('title', ''),
                        'poster_url': f"https://image.tmdb.org/t/p/w500{movie_data.get('poster_path', '')}" if movie_data.get('poster_path') else '',
                        'backdrop_url': f"https://image.tmdb.org/t/p/w780{movie_data.get('backdrop_path', '')}" if movie_data.get('backdrop_path') else '',
                        'overview': movie_data.get('overview', ''),
                        'release_date': movie_data.get('release_date', ''),
                        'rating': movie_data.get('vote_average', 0),
                        'vote_count': movie_data.get('vote_count', 0),
                        'popularity': movie_data.get('popularity', 0)
                    }
                    movies.append(movie_obj)
                
                # Cache the results
                cache.set(cache_key, movies, 300)
                print(f"💾 Cached {len(movies)} results for '{query}'")
            else:
                print(f"❌ TMDB API error: {response.status_code}")
                messages.error(request, 'Error searching for movies. Please try again.')
        
        # Save to recent searches - ONLY if we have results
        if movies:
            print(f"💾 Attempting to save {len(movies[:6])} movies to recent searches")
            save_recent_search(request, movies[:6])  # Save first 6 movies
        
    except Exception as e:
        print(f"❌ Search error: {e}")
        messages.error(request, 'Error searching for movies. Please try again.')
    
    context = {
        'movies': movies,
        'query': query
    }
    return render(request, 'movies/search_results.html', context)

def home(request):
    """Homepage with popular movies and recent searches"""
    # Your existing code for popular movies...
    popular_movies = get_popular_movies()  # Your existing function
    
    # Get recent searches from session
    recent_searches = request.session.get('recently_searched', [])[-6:]  # Last 6 items
    
    context = {
        'popular_movies': popular_movies,
        'recent_searches': recent_searches,
        # ... your other existing context
    }
    return render(request, 'movies/home.html', context)

def clear_recent_searches(request):
    """Clear recent searches from session"""
    if 'recently_searched' in request.session:
        del request.session['recently_searched']
        messages.success(request, 'Recent searches cleared successfully.')
    return redirect('home')

class MovieDetailView(View):
    """Display detailed information about a specific movie"""
    template_name = 'movies/movie_detail.html'
    
    def get(self, request, movie_id):
        try:
            cache_key = f"movie_details_{movie_id}"
            cached_movie = cache.get(cache_key)
            
            if cached_movie:
                movie_details = cached_movie
                print(f"✅ Loaded movie {movie_id} from cache")
            else:
                url = f"https://api.themoviedb.org/3/movie/{movie_id}"
                params = {
                    'api_key': settings.TMDB_API_KEY,
                    'language': 'en-US',
                    'append_to_response': 'credits,videos,recommendations'
                }
                
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    movie_data = response.json()
                    
                    movie_details = {
                        'id': movie_data['id'],
                        'title': movie_data.get('title', 'Unknown Title'),
                        'overview': movie_data.get('overview', 'No description available.'),
                        'poster_url': f"https://image.tmdb.org/t/p/w500{movie_data.get('poster_path', '')}" if movie_data.get('poster_path') else '',
                        'backdrop_url': f"https://image.tmdb.org/t/p/w1280{movie_data.get('backdrop_path', '')}" if movie_data.get('backdrop_path') else '',
                        'rating': movie_data.get('vote_average', 0),
                        'vote_count': movie_data.get('vote_count', 0),
                        'release_date': movie_data.get('release_date', 'Unknown'),
                        'runtime': movie_data.get('runtime', 0),
                        'budget': movie_data.get('budget', 0),
                        'revenue': movie_data.get('revenue', 0),
                        'genres': [genre['name'] for genre in movie_data.get('genres', [])],
                        'cast': movie_data.get('credits', {}).get('cast', [])[:12],
                        'recommendations': movie_data.get('recommendations', {}).get('results', [])[:8],
                    }
                    
                    videos = movie_data.get('videos', {}).get('results', [])
                    trailer = next((video for video in videos if video['type'] == 'Trailer' and video['site'] == 'YouTube'), None)
                    if trailer:
                        movie_details['youtube_trailer'] = trailer['key']
                    
                    cache.set(cache_key, movie_details, 3600)
                    print(f"✅ Fetched movie {movie_id} from TMDB: {movie_details['title']}")
                    
                else:
                    print(f"❌ TMDB API error for movie {movie_id}: {response.status_code}")
                    movie_details = {
                        'title': f'Movie {movie_id}',
                        'overview': 'Movie details not available.',
                        'rating': 0,
                        'release_date': 'Unknown',
                        'genres': [],
                        'cast': [],
                        'recommendations': []
                    }
            
            # Get OTT links for this movie
            print(f"🔄 Fetching OTT links for: {movie_details.get('title')} (ID: {movie_id})")
            ott_links = get_movie_ott_links(movie_id)
            print(f"🎬 Final OTT links for {movie_id}: {ott_links}")
                    
        except Exception as e:
            print(f"❌ Error fetching movie details: {e}")
            movie_details = {
                'title': f'Movie {movie_id}',
                'overview': 'Error loading movie details.',
                'rating': 0,
                'release_date': 'Unknown',
                'genres': [],
                'cast': [],
                'recommendations': []
            }
            ott_links = None
        
        context = {
            'movie': movie_details,
            'ott_links': ott_links,
        }
        return render(request, self.template_name, context)

@login_required
def watchlist_add(request, movie_id):
    """Add movie to user's watchlist"""
    try:
        if 'watchlist' not in request.session:
            request.session['watchlist'] = []
        
        watchlist = request.session['watchlist']
        
        if movie_id not in watchlist:
            watchlist.append(movie_id)
            request.session.modified = True
            messages.success(request, 'Movie added to your watchlist!')
        else:
            messages.info(request, 'Movie is already in your watchlist.')
            
    except Exception as e:
        print(f"Error adding to watchlist: {e}")
        messages.error(request, 'Error adding movie to watchlist.')
    
    return redirect('movie_detail', movie_id=movie_id)

@login_required
def watchlist_remove(request, movie_id):
    """Remove movie from user's watchlist"""
    try:
        if 'watchlist' in request.session:
            watchlist = request.session['watchlist']
            if movie_id in watchlist:
                watchlist.remove(movie_id)
                request.session.modified = True
                messages.success(request, 'Movie removed from your watchlist!')
                
    except Exception as e:
        print(f"Error removing from watchlist: {e}")
        messages.error(request, 'Error removing movie from watchlist.')
    
    return redirect('movie_detail', movie_id=movie_id)

def genre_movies(request, genre_id):
    """Get movies by specific genre"""
    try:
        cache_key = f"genre_{genre_id}_movies"
        cached_movies = cache.get(cache_key)
        
        if cached_movies:
            movies = cached_movies
        else:
            url = f"https://api.themoviedb.org/3/discover/movie"
            params = {
                'api_key': settings.TMDB_API_KEY,
                'language': 'en-US',
                'with_genres': genre_id,
                'sort_by': 'popularity.desc',
                'page': 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                movies_data = data.get('results', [])
                
                movies = []
                for movie_data in movies_data:
                    movie = {
                        'id': movie_data['id'],
                        'title': movie_data.get('title', ''),
                        'poster_url': f"https://image.tmdb.org/t/p/w500{movie_data.get('poster_path', '')}" if movie_data.get('poster_path') else '',
                        'overview': movie_data.get('overview', ''),
                        'release_date': movie_data.get('release_date', ''),
                        'rating': movie_data.get('vote_average', 0)
                    }
                    movies.append(movie)
                
                cache.set(cache_key, movies, 600)
            else:
                movies = []
        
        url = "https://api.themoviedb.org/3/genre/movie/list"
        params = {
            'api_key': settings.TMDB_API_KEY,
            'language': 'en-US'
        }
        
        response = requests.get(url, params=params, timeout=5)
        genre_name = 'Unknown Genre'
        
        if response.status_code == 200:
            data = response.json()
            genres = data.get('genres', [])
            genre_name = next((g['name'] for g in genres if g['id'] == genre_id), 'Unknown Genre')
        
        return render(request, 'movies/genre_movies.html', {
            'movies': movies,
            'genre_name': genre_name,
            'genre_id': genre_id
        })
        
    except Exception as e:
        print(f"Error fetching genre movies: {e}")
        messages.error(request, 'Unable to load movies for this genre.')
        return redirect('home')
    
def askcupid_chat_page(request):
    """Dedicated AskCupid chat page"""
    return render(request, 'movies/askcupid_chat.html')

def get_tmdb_trending_buzz(self):
    """Get trending movies from TMDB - Super easy!"""
    url = "https://api.themoviedb.org/3/trending/movie/week"
    
    params = {
        'api_key': settings.TMDB_API_KEY,
        'language': 'en-US',
        'page': 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            movies = data.get('results', [])[:8]  # Top 8 trending
            
            buzz_items = []
            for movie in movies:
                buzz_items.append({
                    'id': movie.get('id'),
                    'title': movie.get('title'),
                    'description': f"🔥 Trending with {movie.get('vote_count', 0)} votes",
                    'rating': movie.get('vote_average', 0),
                    'poster_url': f"https://image.tmdb.org/t/p/w500{movie.get('poster_path', '')}" if movie.get('poster_path') else '',
                    'backdrop_url': f"https://image.tmdb.org/t/p/w780{movie.get('backdrop_path', '')}" if movie.get('backdrop_path') else '',
                    'release_date': movie.get('release_date', ''),
                    'popularity': movie.get('popularity', 0),
                    'vote_count': movie.get('vote_count', 0),
                    'overview': movie.get('overview', '')[:150] + '...' if movie.get('overview') else 'No description available'
                })
            
            print(f"✅ Fetched {len(buzz_items)} trending movies")
            return buzz_items
        else:
            print(f"❌ TMDB API error: {response.status_code}")
    
    except Exception as e:
        print(f"❌ Error fetching TMDB trending: {e}")
    
    return []
import requests
import random

class BuzzView(View):
    """Buzz page using OMDb API"""

    
    
    def get_omdb_buzz(self):
        """Get popular movies from OMDb API"""
        api_key = "your_omdb_api_key_here"  # REPLACE WITH YOUR KEY
        
        # Popular movie titles to search for
        popular_titles = [
            'Avengers', 'Spider-Man', 'Batman', 'Superman', 'Wonder Woman',
            'Star Wars', 'Harry Potter', 'Lord of the Rings', 'Iron Man',
            'Black Panther', 'Avatar', 'Titanic', 'Jurassic Park', 'The Matrix',
            'Inception', 'The Dark Knight', 'Pulp Fiction', 'Forrest Gump'
        ]
        
        buzz_movies = []
        
        # Shuffle and pick 12 random titles
        random.shuffle(popular_titles)
        selected_titles = popular_titles[:12]
        
        print(f"🔍 Searching OMDb for: {selected_titles}")
        
        for title in selected_titles:
            url = "http://www.omdbapi.com/"
            params = {
                'apikey': api_key,
                't': title,
                'type': 'movie',
                'plot': 'short'
            }
            
            try:
                response = requests.get(url, params=params, timeout=10)
                print(f"📡 OMDb response for '{title}': {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('Response') == 'True':
                        # Process the movie data
                        movie_data = {
                            'id': data.get('imdbID', f"tt{random.randint(1000000, 9999999)}"),
                            'title': data.get('Title', title),
                            'year': data.get('Year', ''),
                            'rating': float(data.get('imdbRating', 0)) if data.get('imdbRating') and data.get('imdbRating') != 'N/A' else random.uniform(6.0, 9.0),
                            'poster_url': data.get('Poster', ''),
                            'plot': data.get('Plot', 'No description available.'),
                            'genre': data.get('Genre', 'Action, Adventure'),
                            'director': data.get('Director', 'Unknown'),
                            'runtime': data.get('Runtime', 'N/A'),
                            'actors': data.get('Actors', ''),
                            'type': 'omdb'
                        }
                        buzz_movies.append(movie_data)
                        print(f"✅ Added: {movie_data['title']}")
                    else:
                        print(f"❌ OMDb no data for '{title}': {data.get('Error')}")
                else:
                    print(f"❌ OMDb HTTP error for '{title}': {response.status_code}")
                    
            except Exception as e:
                print(f"❌ OMDb request error for '{title}': {e}")
                continue
        
        print(f"📊 Total OMDb movies found: {len(buzz_movies)}")
        return buzz_movies
    
    def get_fallback_buzz(self):
        """Fallback mock data if OMDb fails"""
        print("🔄 Using fallback mock data")
        
        mock_movies = [
            {
                'id': 'tt4154796',
                'title': 'Avengers: Endgame',
                'year': '2019',
                'rating': 8.4,
                'poster_url': 'https://via.placeholder.com/500x750/FF6B6B/white?text=Avengers+Endgame',
                'plot': 'After the devastating events of Avengers: Infinity War, the universe is in ruins.',
                'genre': 'Action, Adventure, Drama',
                'director': 'Anthony Russo, Joe Russo',
                'runtime': '181 min',
                'actors': 'Robert Downey Jr., Chris Evans, Mark Ruffalo',
                'type': 'fallback'
            },
            {
                'id': 'tt6320628',
                'title': 'Spider-Man: Far From Home',
                'year': '2019',
                'rating': 7.5,
                'poster_url': 'https://via.placeholder.com/500x750/4ECDC4/white?text=Spider-Man',
                'plot': 'Following the events of Avengers: Endgame, Spider-Man must step up.',
                'genre': 'Action, Adventure, Sci-Fi',
                'director': 'Jon Watts',
                'runtime': '129 min',
                'actors': 'Tom Holland, Samuel L. Jackson, Jake Gyllenhaal',
                'type': 'fallback'
            },
            {
                'id': 'tt3480822',
                'title': 'Black Widow',
                'year': '2021',
                'rating': 6.7,
                'poster_url': 'https://via.placeholder.com/500x750/45B7D1/white?text=Black+Widow',
                'plot': 'Natasha Romanoff confronts the darker parts of her ledger.',
                'genre': 'Action, Adventure, Sci-Fi',
                'director': 'Cate Shortland',
                'runtime': '134 min',
                'actors': 'Scarlett Johansson, Florence Pugh, David Harbour',
                'type': 'fallback'
            },
            {
                'id': 'tt9376612',
                'title': 'Shang-Chi',
                'year': '2021',
                'rating': 7.4,
                'poster_url': 'https://via.placeholder.com/500x750/96CEB4/white?text=Shang-Chi',
                'plot': 'Shang-Chi must confront the past he thought he left behind.',
                'genre': 'Action, Adventure, Fantasy',
                'director': 'Destin Daniel Cretton',
                'runtime': '132 min',
                'actors': 'Simu Liu, Awkwafina, Tony Chiu-Wai Leung',
                'type': 'fallback'
            },
            {
                'id': 'tt9032400',
                'title': 'Eternals',
                'year': '2021',
                'rating': 6.3,
                'poster_url': 'https://via.placeholder.com/500x750/FECA57/white?text=Eternals',
                'plot': 'The saga of the Eternals, a race of immortal beings.',
                'genre': 'Action, Adventure, Drama',
                'director': 'Chloé Zhao',
                'runtime': '156 min',
                'actors': 'Gemma Chan, Richard Madden, Angelina Jolie',
                'type': 'fallback'
            },
            {
                'id': 'tt10872600',
                'title': 'Spider-Man: No Way Home',
                'year': '2021',
                'rating': 8.2,
                'poster_url': 'https://via.placeholder.com/500x750/9980FA/white?text=Spider-Man+NWH',
                'plot': 'Peter Parker seeks help from Doctor Strange when his identity is revealed.',
                'genre': 'Action, Adventure, Fantasy',
                'director': 'Jon Watts',
                'runtime': '148 min',
                'actors': 'Tom Holland, Zendaya, Benedict Cumberbatch',
                'type': 'fallback'
            }
        ]
        return mock_movies
    
    def get(self, request):
        print("🚀 Buzz page accessed - Using OMDb API")
        
        # Try OMDb API first
        buzz_movies = self.get_omdb_buzz()
        
        # If OMDb returns no data, use fallback
        if not buzz_movies:
            print("🔄 OMDb returned no data, using fallback")
            buzz_movies = self.get_fallback_buzz()
        
        print(f"📊 Final buzz data: {len(buzz_movies)} movies")
        
        context = {
            'buzz_movies': buzz_movies,
            'total_movies': len(buzz_movies),
            'source': 'OMDb API' if buzz_movies and buzz_movies[0].get('type') == 'omdb' else 'Fallback Data'
        }
        
        return render(request, 'movies/buzz.html', context)
    def test_omdb_key(self):
        """Test if OMDb API key is valid"""
        api_key = settings.OMDB_API_KEY
        
        print(f"🔑 Testing OMDb API key: {api_key[:8]}...")
        
        # Test with a simple search
        url = "http://www.omdbapi.com/"
        params = {
            'apikey': api_key,
            't': 'Avengers',
            'type': 'movie'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            print(f"🧪 Test response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"🧪 Test response data: {data}")
                
                if data.get('Response') == 'True':
                    print("✅ OMDb API key is VALID")
                    return True
                else:
                    print(f"❌ OMDb API key error: {data.get('Error')}")
                    return False
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Test request failed: {e}")
            return False