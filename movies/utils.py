def get_movie_ott_links(movie_id):
    """
    Get OTT/streaming provider links for a movie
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
            return None
            
        data = response.json()
        print(f"📦 Raw OTT data: {json.dumps(data, indent=2)}")
        
        # Get results for India (IN) or US
        providers_data = data.get('results', {})
        print(f"🌍 Available countries: {list(providers_data.keys())}")
        
        # Priority: IN -> US -> Any available
        country_codes = ['IN', 'US', 'GB', 'CA', 'AU']
        
        for country_code in country_codes:
            if country_code in providers_data:
                country_providers = providers_data[country_code]
                print(f"✅ Found providers for {country_code}: {country_providers}")
                
                ott_data = {
                    'flatrate': country_providers.get('flatrate', []),  # Subscription services
                    'rent': country_providers.get('rent', []),  # Rent options
                    'buy': country_providers.get('buy', []),  # Buy options
                    'country': country_code
                }
                
                # Log provider counts
                print(f"📊 {country_code} - Flatrate: {len(ott_data['flatrate'])}, Rent: {len(ott_data['rent'])}, Buy: {len(ott_data['buy'])}")
                return ott_data
        
        print("❌ No OTT providers found for any supported country")
        return None
        
    except Exception as e:
        print(f"❌ Error fetching OTT links: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return None