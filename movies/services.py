import requests
from django.conf import settings
from django.core.cache import cache
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .models import Movie, Genre

class TMDBService:
    BASE_URL = "https://api.themoviedb.org/3"
    
    def __init__(self):
        self.api_key = settings.TMDB_API_KEY
        self.session = requests.Session()
        
        # Add retry strategy to handle connection issues
        retry_strategy = Retry(
            total=3,  # Maximum number of retries
            backoff_factor=1,  # Wait 1, 2, 4 seconds between retries
            status_forcelist=[429, 500, 502, 503, 504],  # HTTP status codes to retry on
            allowed_methods=["HEAD", "GET", "OPTIONS"]  # Methods to retry
        )
        
        # Mount the retry strategy to both HTTP and HTTPS
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Set default headers
        self.session.headers.update({
            'User-Agent': 'MovieApp/1.0',
            'Accept': 'application/json'
        })
    
    def make_request(self, endpoint, params=None):
        if params is None:
            params = {}
        
        params['api_key'] = self.api_key
        url = f"{self.BASE_URL}/{endpoint}"
        
        try:
            # Added timeout and better exception handling
            response = self.session.get(url, params=params, timeout=(3.05, 10))  # (connect_timeout, read_timeout)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"API returned status code: {response.status_code} for {endpoint}")
                
        except requests.exceptions.Timeout:
            print(f"Timeout error while fetching {endpoint}")
        except requests.exceptions.ConnectionError as e:
            print(f"Connection error while fetching {endpoint}: {e}")
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error while fetching {endpoint}: {e}")
        except Exception as e:
            print(f"Unexpected error while fetching {endpoint}: {e}")
        
        return None
    
    def get_popular_movies(self):
        cache_key = "popular_movies"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request("movie/popular", {
            'language': 'en-US',
            'page': 1,
            'region': 'US'
        })
        
        if data and 'results' in data:
            movies = data['results'][:12]
            cache.set(cache_key, movies, 600)  # Cache for 10 minutes
            return movies
        
        return []  # Return empty list instead of None
    
    def search_movies(self, query):
        if not query or len(query.strip()) < 2:
            return []
        
        # Add cache for search results with query-specific key
        cache_key = f"search_{query.lower().strip()}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request("search/movie", {
            'query': query,
            'language': 'en-US',
            'page': 1
        })
        
        if data and 'results' in data:
            results = data['results']
            cache.set(cache_key, results, 300)  # Cache search results for 5 minutes
            return results
        
        return []
    
    def get_movie_details(self, movie_id):
        # Cache movie details individually
        cache_key = f"movie_details_{movie_id}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request(f"movie/{movie_id}", {
            'append_to_response': 'videos,credits'
        })
        
        if data:
            cache.set(cache_key, data, 3600)  # Cache movie details for 1 hour
            return data
        
        return None
    
    def get_genres(self):
        cache_key = "movie_genres"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request("genre/movie/list")
        if data and 'genres' in data:
            cache.set(cache_key, data['genres'], 3600)  # Cache for 1 hour
            return data['genres']
        
        return []  # Return empty list instead of None
    
    def get_now_playing(self):
        """Additional method for now playing movies with error handling"""
        cache_key = "now_playing_movies"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request("movie/now_playing", {
            'language': 'en-US',
            'page': 1,
            'region': 'US'
        })
        
        if data and 'results' in data:
            movies = data['results'][:12]
            cache.set(cache_key, movies, 600)  # Cache for 10 minutes
            return movies
        
        return []
    
    def get_upcoming_movies(self):
        """Additional method for upcoming movies with error handling"""
        cache_key = "upcoming_movies"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        data = self.make_request("movie/upcoming", {
            'language': 'en-US',
            'page': 1,
            'region': 'US'
        })
        
        if data and 'results' in data:
            movies = data['results'][:12]
            cache.set(cache_key, movies, 600)  # Cache for 10 minutes
            return movies
        
        return []