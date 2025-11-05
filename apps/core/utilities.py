from apps.movies.services import TMDBService

def featured_movies(request):
    tmdb_service = TMDBService()
    return {
        'featured_movies': tmdb_service.get_popular_movies()[:8]
    }