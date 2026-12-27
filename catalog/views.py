from django.shortcuts import render
from django.http import JsonResponse
from .services import (
    get_media_list, get_media_details, get_media_credits, 
    get_media_recommendations, get_person_details, search_media, GENRES,
    TV_GENRES, KEYWORDS, get_anime_catalog, is_anime_media,
    is_anime_result, resolve_anime_mapping, build_anime_servers,
)

ANIME_SUBTYPES = [('all', 'All Anime'), ('tv', 'Series'), ('movie', 'Movies')]


def home(request):
    query = request.GET.get('q', '').strip()
    selected_genre = request.GET.get('genre', '').lower()
    type_filter = request.GET.get('type', 'all').lower()
    if type_filter not in {'all', 'movie', 'tv', 'anime'}:
        type_filter = 'all'
    subtype = request.GET.get('subtype', 'all').lower()
    if subtype not in {'all', 'movie', 'tv'}:
        subtype = 'all'
    try:
        page = max(1, int(request.GET.get('page', 1)))
    except ValueError:
        page = 1
    
    genre_id = GENRES.get(selected_genre)

    # Search mode
    if query:
        search_results = search_media(query)
        if type_filter == 'anime':
            search_results = [
                item for item in search_results
                if is_anime_result(item) and (
                    subtype == 'all' or item.get('media_type') == subtype
                )
            ]
            for item in search_results:
                item['is_anime'] = True
        elif type_filter in {'movie', 'tv'}:
            search_results = [
                item for item in search_results
                if item.get('media_type') == type_filter and not is_anime_result(item)
            ]
        if type_filter == 'anime':
            context = {
                'query': query,
                'search_results': search_results,
                'type_filter': type_filter,
                'selected_subtype': subtype,
                'anime_subtypes': ANIME_SUBTYPES,
            }
            return render(request, 'catalog/anime.html', context)
            
        context = {
            'query': query,
            'search_results': search_results,
            'type_filter': type_filter,
        }
    elif type_filter == 'anime':
        context = get_anime_catalog(selected_genre, subtype, page)
        context.update({
            'type_filter': type_filter,
            'selected_genre': selected_genre,
            'selected_subtype': subtype,
            'anime_subtypes': ANIME_SUBTYPES,
            'current_page': page,
            'next_page': page + 1,
        })
        return render(request, 'catalog/anime.html', context)
    # Genre filter mode
    elif selected_genre and (genre_id or TV_GENRES.get(selected_genre) or KEYWORDS.get(selected_genre)):
        movies = []
        shows = []
        
        if type_filter in ['all', 'movie'] and (genre_id or KEYWORDS.get(selected_genre)):
            movies = get_media_list(
                media_type="movie", page=page, genre_id=genre_id,
                keyword_id=None if genre_id else KEYWORDS.get(selected_genre),
            )
        if type_filter in ['all', 'tv'] and (TV_GENRES.get(selected_genre) or KEYWORDS.get(selected_genre)):
            use_keyword = selected_genre == 'romance' or not TV_GENRES.get(selected_genre)
            shows = get_media_list(
                media_type="tv", page=page,
                genre_id=None if use_keyword else TV_GENRES.get(selected_genre),
                keyword_id=KEYWORDS.get(selected_genre) if use_keyword else None,
            )
        if type_filter == 'movie':
            movies = [item for item in movies if not is_anime_result(item)]
        if type_filter == 'tv':
            shows = [item for item in shows if not is_anime_result(item)]

        context = {
            'selected_genre': selected_genre,
            'type_filter': type_filter,
            'movies': movies,
            'shows': shows,
            'current_page': page,
            'next_page': page + 1,
        }
    # Default Home view
    else:
        trending_movies = []
        popular_movies = []
        trending_shows = []
        popular_shows = []
        hero_item = None

        if type_filter in ['all', 'movie']:
            trending_movies = get_media_list(media_type="movie", category="trending", page=page)
            popular_movies = get_media_list(media_type="movie", category="popular", page=page)
            
        if type_filter in ['all', 'tv']:
            trending_shows = get_media_list(media_type="tv", category="trending", page=page)
            popular_shows = get_media_list(media_type="tv", category="popular", page=page)
        if type_filter == 'movie':
            trending_movies = [item for item in trending_movies if not is_anime_result(item)]
            popular_movies = [item for item in popular_movies if not is_anime_result(item)]
        if type_filter == 'tv':
            trending_shows = [item for item in trending_shows if not is_anime_result(item)]
            popular_shows = [item for item in popular_shows if not is_anime_result(item)]

        # Set hero banner item
        if trending_movies:
            hero_item = trending_movies[0]
            hero_type = 'movie'
        elif trending_shows:
            hero_item = trending_shows[0]
            hero_type = 'tv'
        else:
            hero_type = 'movie'

        context = {
            'hero_item': hero_item,
            'hero_type': hero_type,
            'type_filter': type_filter,
            'trending_movies': trending_movies[1:] if (hero_item and hero_type == 'movie') else trending_movies,
            'popular_movies': popular_movies,
            'trending_shows': trending_shows[1:] if (hero_item and hero_type == 'tv') else trending_shows,
            'popular_shows': popular_shows,
            'current_page': page,
            'next_page': page + 1,
        }
        
    return render(request, 'catalog/home.html', context)

def watch(request, media_type, tmdb_id):
    details = get_media_details(media_type, tmdb_id)
    cast = get_media_credits(media_type, tmdb_id)
    recommendation_data = get_media_recommendations(media_type, tmdb_id)
    try:
        season = max(1, int(request.GET.get('season', 1)))
        episode = max(1, int(request.GET.get('episode', 1)))
    except ValueError:
        season = episode = 1
    anime_audio = 'dub' if request.GET.get('audio') == 'dub' else 'sub'

    episodes_list = []
    if media_type == 'tv' and details:
        seasons_data = details.get('seasons', [])
        current_season_info = next((s for s in seasons_data if s.get('season_number') == season), None)
        ep_count = current_season_info.get('episode_count', 10) if current_season_info else 10
        episodes_list = list(range(1, ep_count + 1))

    is_anime = is_anime_media(details)
    anime_meta = resolve_anime_mapping(details, media_type, season, episode) if is_anime else None
    servers_by_audio = None
    if is_anime:
        servers_by_audio = {
            'sub': build_anime_servers(anime_meta, 'sub', media_type, tmdb_id, season, episode),
            'dub': build_anime_servers(anime_meta, 'dub', media_type, tmdb_id, season, episode),
        }
        servers = servers_by_audio[anime_audio]
    elif media_type == 'movie':
        servers = [
            {'name': 'Server 1 (VidLink)', 'url': f"https://vidlink.pro/movie/{tmdb_id}"},
            {'name': 'Server 2 (2Embed)', 'url': f"https://www.2embed.cc/embed/{tmdb_id}"},
            {'name': 'Server 3 (VidSrc.me)', 'url': f"https://vidsrc.me/embed/movie/{tmdb_id}"},
        ]
    else:
        servers = [
            {'name': 'Server 1 (VidLink)', 'url': f"https://vidlink.pro/tv/{tmdb_id}/{season}/{episode}"},
            {'name': 'Server 2 (2Embed)', 'url': f"https://www.2embed.cc/embedtv/{tmdb_id}&s={season}&e={episode}"},
            {'name': 'Server 3 (VidSrc.me)', 'url': f"https://vidsrc.me/embed/tv/{tmdb_id}/{season}/{episode}"},
        ]

    context = {
        'details': details,
        'cast': cast,
        'recommendations': recommendation_data['results'] if recommendation_data else [],
        'recommendations_has_more': recommendation_data['total_pages'] > 1 if recommendation_data else False,
        'recommendations_error': recommendation_data is None,
        'continue_watching_item': {
            'id': tmdb_id,
            'title': (details.get('title') or details.get('name') or 'Untitled') if details else 'Untitled',
            'poster_path': details.get('poster_path') if details else None,
            'media_type': media_type,
            'vote_average': details.get('vote_average') if details else None,
            'season': season,
            'episode': episode,
            'is_anime': is_anime,
        },
        'servers': servers,
        'servers_by_audio': servers_by_audio,
        'is_anime': is_anime,
        'anime_meta': anime_meta,
        'anime_audio': anime_audio,
        'media_type': media_type,
        'tmdb_id': tmdb_id,
        'season': season,
        'episode': episode,
        'episodes_list': episodes_list,
    }
    return render(request, 'catalog/watch.html', context)

def media_recommendations_api(request, media_type, tmdb_id):
    if media_type not in {'movie', 'tv'}:
        return JsonResponse({'error': 'Unsupported media type.'}, status=404)

    try:
        page = int(request.GET.get('page', 2))
    except ValueError:
        return JsonResponse({'error': 'Page must be a number.'}, status=400)

    if not 2 <= page <= 500:
        return JsonResponse({'error': 'Page must be between 2 and 500.'}, status=400)

    recommendation_data = get_media_recommendations(media_type, tmdb_id, page)
    if recommendation_data is None:
        return JsonResponse({'error': 'Could not load recommendations.'}, status=502)

    results = [
        {
            'id': item.get('id'),
            'title': item.get('title') or item.get('name') or 'Untitled',
            'media_type': media_type,
            'poster_path': item.get('poster_path'),
            'vote_average': item.get('vote_average'),
            'release_date': item.get('release_date') or item.get('first_air_date') or '',
        }
        for item in recommendation_data['results']
    ]
    return JsonResponse({
        'results': results,
        'has_more': page < recommendation_data['total_pages'],
    })

def actor_detail(request, person_id):
    person, filmography = get_person_details(person_id)
    
    # Process filmography to ensure media_type and title fields exist
    processed_filmography = []
    if filmography:
        for item in filmography:
            # Fallback determination for media_type
            m_type = item.get('media_type')
            if not m_type:
                m_type = 'tv' if 'first_air_date' in item or 'name' in item else 'movie'
            
            display_title = item.get('title') or item.get('name') or 'Untitled'
            
            processed_filmography.append({
                'id': item.get('id'),
                'title': display_title,
                'media_type': m_type,
                'poster_path': item.get('poster_path'),
                'vote_average': round(item.get('vote_average', 0), 1) if item.get('vote_average') else None,
                'character': item.get('character', ''),
            })
    
    # Initial load of 12 works
    initial_works = processed_filmography[:12]
    
    context = {
        'person': person,
        'filmography': initial_works,
        'total_works': len(processed_filmography),
    }
    return render(request, 'catalog/actor.html', context)

def actor_works_api(request, person_id):
    """API endpoint to fetch chunked actor filmography for infinite scrolling."""
    page = int(request.GET.get('page', 1))
    page_size = 12
    
    _, filmography = get_person_details(person_id)
    
    processed_filmography = []
    if filmography:
        for item in filmography:
            m_type = item.get('media_type')
            if not m_type:
                m_type = 'tv' if 'first_air_date' in item or 'name' in item else 'movie'
            
            display_title = item.get('title') or item.get('name') or 'Untitled'
            
            processed_filmography.append({
                'id': item.get('id'),
                'title': display_title,
                'media_type': m_type,
                'poster_path': item.get('poster_path'),
                'vote_average': round(item.get('vote_average', 0), 1) if item.get('vote_average') else None,
                'character': item.get('character', ''),
            })
            
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    
    chunk = processed_filmography[start_idx:end_idx]
    has_more = end_idx < len(processed_filmography)
    
    return JsonResponse({
        'works': chunk,
        'has_more': has_more
    })

def watchlist(request):
    return render(request, 'catalog/watchlist.html')

def search_suggestions(request):
    query = request.GET.get('q', '').strip()
    if not query or len(query) < 2:
        return JsonResponse({'results': []})

    raw_results = search_media(query)
    cleaned_results = []

    for item in raw_results[:7]:
        media_type = item.get('media_type', 'movie')
        title = item.get('title') or item.get('name') or 'Untitled'
        release_date = item.get('release_date') or item.get('first_air_date') or ''
        year = release_date[:4] if release_date else ''
        
        cleaned_results.append({
            'id': item.get('id'),
            'title': title,
            'media_type': media_type,
            'poster_path': item.get('poster_path'),
            'year': year,
            'vote_average': round(item.get('vote_average', 0), 1),
            'is_anime': is_anime_result(item),
        })

    return JsonResponse({'results': cleaned_results})