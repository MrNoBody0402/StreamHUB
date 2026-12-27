import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

TMDB_READ_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI0OTliNDA0N2ZmMWQwNDViOTIyM2I5Y2U3MGUzODU0OSIsIm5iZiI6MTc5MjE2NTA2NC42OTkwMDAxLCJzdWIiOiI2YWQyNDRjODFhMWI1OTlmOWNjNjMwYWIiLCJzY29wZXMiOlsiYXBpX3JlYWQiXSwidmVyc2lvbiI6MX0.vh43kyFptJyGO88URqMRSiiL7QsDiIc6EqE1QfSY4UY"
BASE_URL = "https://api.themoviedb.org/3"

HEADERS = {
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_READ_TOKEN}"
}

GENRES = {
    'action': 28,
    'adventure': 12,
    'animation': 16,
    'comedy': 35,
    'crime': 80,
    'documentary': 99,
    'drama': 18,
    'family': 10751,
    'fantasy': 14,
    'history': 36,
    'horror': 27,
    'music': 10402,
    'mystery': 9648,
    'romance': 10749,
    'scifi': 878,
    'thriller': 53,
    'tvmovie': 10770,
    'war': 10752,
    'western': 37,
}

TV_GENRES = {
    'action': 10759,
    'adventure': 10759,
    'action_adventure': 10759,
    'animation': 16,
    'comedy': 35,
    'crime': 80,
    'documentary': 99,
    'drama': 18,
    'family': 10751,
    'fantasy': 10765,
    'horror': 9648,
    'kids': 10762,
    'mystery': 9648,
    'reality': 10764,
    'romance': 10749,
    'scifi': 10765,
    'scifi_fantasy': 10765,
    'soap': 10766,
    'thriller': 80,
    'war_politics': 10768,
    'war': 10768,
    'western': 37,
}

KEYWORDS = {
    'isekai': 237451,
    'mecha': 10046,
    'romance': 9840,
    'sliceoflife': 9914,
    'sports': 6075,
    'supernatural': 6152,
}

ANILIST_URL = 'https://graphql.anilist.co'
_ANIME_MAPPING_CACHE = {}
_ANIME_MAPPING_CACHE_TTL = 12 * 60 * 60


def is_anime_result(item):
    return (
        16 in (item.get('genre_ids') or [])
        and item.get('original_language') == 'ja'
    )


def is_anime_media(details):
    if not details:
        return False
    has_animation = any(
        str(genre.get('id', '')) == '16' or str(genre.get('name', '')).lower() == 'animation'
        for genre in (details.get('genres') or [])
        if isinstance(genre, dict)
    )
    if not has_animation:
        return False
    if str(details.get('original_language', '')).lower() == 'ja':
        return True
    if any(str(country).upper() == 'JP' for country in (details.get('origin_country') or [])):
        return True
    return any(
        str(country.get('iso_3166_1', '')).upper() == 'JP'
        for country in (details.get('production_countries') or [])
        if isinstance(country, dict)
    )


def get_anime_list(media_type='tv', page=1, genre_id=None, keyword_id=None,
                   sort_by='popularity.desc', min_votes=None):
    genres = f'16,{genre_id}' if genre_id and genre_id != 16 else '16'
    params = {
        'with_genres': genres,
        'with_original_language': 'ja',
        'sort_by': sort_by,
        'page': page,
    }
    if keyword_id:
        params['with_keywords'] = keyword_id
    if min_votes:
        params['vote_count.gte'] = min_votes
    try:
        response = requests.get(
            f'{BASE_URL}/discover/{media_type}',
            headers=HEADERS,
            params=params,
            timeout=12,
        )
        response.raise_for_status()
        return [
            {**item, 'media_type': media_type, 'is_anime': True}
            for item in response.json().get('results', [])
        ]
    except (requests.RequestException, ValueError) as exc:
        print(f'Error fetching anime {media_type}: {exc}')
        return []


def get_anime_catalog(genre='', subtype='all', page=1):
    genre = (genre or '').lower()
    page = max(1, int(page))
    subtype = subtype if subtype in {'all', 'movie', 'tv'} else 'all'
    genre_id = GENRES.get(genre)
    tv_genre_id = TV_GENRES.get(genre)
    keyword_id = KEYWORDS.get(genre)
    want_movies = subtype in {'all', 'movie'}
    want_shows = subtype in {'all', 'tv'}

    if genre and (genre_id or tv_genre_id or keyword_id):
        jobs = []
        if want_movies:
            jobs.append({
                'media_type': 'movie',
                'page': page,
                'genre_id': genre_id,
                'keyword_id': None if genre_id else keyword_id,
            })
        if want_shows:
            jobs.append({
                'media_type': 'tv',
                'page': page,
                'genre_id': None if keyword_id else tv_genre_id,
                'keyword_id': keyword_id,
            })
        with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
            results = list(executor.map(lambda options: get_anime_list(**options), jobs))
        result_by_type = {job['media_type']: result for job, result in zip(jobs, results)}
        return {
            'mode': 'anime-genre',
            'anime_movies': result_by_type.get('movie', []),
            'anime_shows': result_by_type.get('tv', []),
        }

    jobs = []
    if want_shows:
        jobs.extend([
            {'media_type': 'tv', 'page': page},
            {'media_type': 'tv', 'page': page, 'sort_by': 'vote_average.desc', 'min_votes': 250},
        ])
    if want_movies:
        jobs.append({'media_type': 'movie', 'page': page})
    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        results = list(executor.map(lambda options: get_anime_list(**options), jobs))
    result_by_query = {tuple(sorted(job.items())): result for job, result in zip(jobs, results)}
    popular_shows = result_by_query.get(tuple(sorted({'media_type': 'tv', 'page': page}.items())), [])
    top_shows = result_by_query.get(tuple(sorted({
        'media_type': 'tv', 'page': page, 'sort_by': 'vote_average.desc', 'min_votes': 250,
    }.items())), [])
    popular_movies = result_by_query.get(tuple(sorted({'media_type': 'movie', 'page': page}.items())), [])

    hero_pool = (top_shows[:6] + popular_shows) if want_shows else popular_movies
    hero = None if page > 1 else next(
        (item for item in hero_pool if item.get('backdrop_path') and item.get('vote_average', 0) >= 8),
        None,
    ) or next((item for item in hero_pool if item.get('backdrop_path')), None)
    if hero:
        hero_type = hero.get('media_type', 'tv' if want_shows else 'movie')
        if hero_type == 'tv':
            popular_shows = [item for item in popular_shows if item.get('id') != hero.get('id')]
            top_shows = [item for item in top_shows if item.get('id') != hero.get('id')]
        else:
            popular_movies = [item for item in popular_movies if item.get('id') != hero.get('id')]
    else:
        hero_type = 'tv' if want_shows else 'movie'

    show_ids = set()
    unique_shows = []
    for item in top_shows + popular_shows:
        if item.get('id') not in show_ids:
            show_ids.add(item.get('id'))
            unique_shows.append(item)

    return {
        'mode': 'anime',
        'anime_movies': popular_movies,
        'anime_shows': unique_shows,
        'hero_item': hero,
        'hero_type': hero_type,
    }


def _normalize_anime_title(title):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9\s]', ' ', str(title or '').lower())).strip()


def _query_anilist(search, formats):
    query = '''
      query ($search: String, $formats: [MediaFormat]) {
        Page(page: 1, perPage: 10) {
          media(search: $search, type: ANIME, format_in: $formats,
                sort: [SEARCH_MATCH, POPULARITY_DESC]) {
            id idMal format episodes popularity
            startDate { year }
            title { romaji english native }
          }
        }
      }
    '''
    response = requests.post(
        ANILIST_URL,
        json={'query': query, 'variables': {'search': search, 'formats': formats}},
        timeout=9,
    )
    response.raise_for_status()
    return response.json().get('data', {}).get('Page', {}).get('media', [])


def _score_anime_candidate(item, target_titles, target_year, is_movie, season=1):
    titles = [
        _normalize_anime_title(item.get('title', {}).get(key))
        for key in ('english', 'romaji', 'native')
        if item.get('title', {}).get(key)
    ]
    score = 45 if is_movie and item.get('format') == 'MOVIE' else 0
    if not is_movie and item.get('format') in {'TV', 'TV_SHORT', 'ONA', 'OVA'}:
        score += 35
    for target in target_titles:
        for candidate in titles:
            if candidate == target:
                score += 120
            elif candidate.startswith(target) or target.startswith(candidate):
                score += 65
            elif target in candidate or candidate in target:
                score += 40
    if not is_movie and season > 1:
        season_markers = (
            f'season {season}', f'{season}nd season', f'{season}rd season',
            f'{season}th season', f'part {season}', f's{season}',
        )
        if any(marker in title for title in titles for marker in season_markers):
            score += 45
    item_year = (item.get('startDate') or {}).get('year')
    if target_year and item_year:
        difference = abs(target_year - item_year)
        score += 70 if difference == 0 else 35 if difference == 1 else 10 if difference <= 2 else -min(40, difference * 4)
    score += min(20, (item.get('popularity') or 0) / 20000)
    return score


def _absolute_episode(details, season, episode):
    previous = sum(
        int(item.get('episode_count') or 0)
        for item in details.get('seasons', [])
        if 0 < item.get('season_number', 0) < season
    )
    return previous + episode


def resolve_anime_mapping(details, media_type, season=1, episode=1):
    is_movie = media_type == 'movie'
    title = str(details.get('title') or details.get('name') or '').strip()
    original_title = str(details.get('original_title') or details.get('original_name') or '').strip()
    if not title and not original_title:
        return None

    season = 1 if is_movie else max(1, int(season))
    episode = 1 if is_movie else max(1, int(episode))
    cache_key = f'{media_type}:{details.get("id")}:s{season}'
    cached = _ANIME_MAPPING_CACHE.get(cache_key)
    if cached and time.time() - cached[0] < _ANIME_MAPPING_CACHE_TTL:
        result = dict(cached[1])
        result['episodeNumber'] = 1 if is_movie else (
            _absolute_episode(details, season, episode) if result['useAbsoluteEpisode'] else episode
        )
        return result

    formats = ['MOVIE'] if is_movie else ['TV', 'TV_SHORT', 'ONA', 'OVA']
    release = details.get('release_date') if is_movie else details.get('first_air_date')
    target_year = int(release[:4]) if release and release[:4].isdigit() else None
    try:
        season_info = next(
            (item for item in (details.get('seasons') or []) if item.get('season_number') == season),
            None,
        )
        season_release = (season_info or {}).get('air_date') or release or ''
        season_year = int(season_release[:4]) if season_release[:4].isdigit() else target_year
        season_name = str((season_info or {}).get('name') or '').strip()
        descriptive_season = (
            season_name and season_name.lower() != title.lower()
            and not re.fullmatch(r'season\s*\d+', season_name, re.IGNORECASE)
            and season_name.lower() != 'specials'
        )
        season_results = []
        if not is_movie and season > 1:
            season_queries = []
            if descriptive_season:
                season_queries.append(f'{title} {season_name}')
            season_queries.append(f'{title} Season {season}')
            for season_query in season_queries:
                season_results.extend(_query_anilist(season_query, formats))
                if len(season_results) >= 6:
                    break
            unique_seasons = {item.get('id'): item for item in season_results if item.get('id')}
            if unique_seasons:
                season_targets = [_normalize_anime_title(query) for query in season_queries]
                season_targets.append(_normalize_anime_title(title))
                season_best = max(
                    unique_seasons.values(),
                    key=lambda item: _score_anime_candidate(item, season_targets, season_year, False, season),
                )
                season_score = _score_anime_candidate(
                    season_best, season_targets, season_year, False, season
                )
                if season_score >= 90:
                    season_episode_count = (season_info or {}).get('episode_count') or 0
                    total_episodes = int(season_best.get('episodes') or 0)
                    base_year = target_year
                    matched_start_year = (season_best.get('startDate') or {}).get('year')
                    use_absolute = (
                        (not total_episodes and matched_start_year and base_year and matched_start_year == base_year)
                        or (
                            total_episodes and _absolute_episode(details, season, 1) > 1
                            and total_episodes > season_episode_count * 1.6
                        )
                    )
                    metadata = {
                        'anilistId': season_best.get('id'),
                        'malId': season_best.get('idMal'),
                        'title': (season_best.get('title') or {}).get('english')
                                 or (season_best.get('title') or {}).get('romaji') or title,
                        'format': season_best.get('format'),
                        'useAbsoluteEpisode': use_absolute,
                    }
                    if len(_ANIME_MAPPING_CACHE) >= 250:
                        oldest_key = min(_ANIME_MAPPING_CACHE, key=lambda key: _ANIME_MAPPING_CACHE[key][0])
                        del _ANIME_MAPPING_CACHE[oldest_key]
                    _ANIME_MAPPING_CACHE[cache_key] = (time.time(), metadata)
                    metadata['episodeNumber'] = (
                        _absolute_episode(details, season, episode) if use_absolute else episode
                    )
                    return metadata

        results = _query_anilist(title or original_title, formats)
        if not results and original_title and original_title != title:
            results = _query_anilist(original_title, formats)
        if not results:
            return None
        targets = list(dict.fromkeys(
            value for value in (_normalize_anime_title(title), _normalize_anime_title(original_title)) if value
        ))
        best = max(
            results,
            key=lambda item: _score_anime_candidate(
                item, targets, season_year if season == 1 else target_year, is_movie
            ),
        )
        metadata = {
            'anilistId': best.get('id'),
            'malId': best.get('idMal'),
            'title': (best.get('title') or {}).get('english') or (best.get('title') or {}).get('romaji') or title,
            'format': best.get('format'),
            'useAbsoluteEpisode': not is_movie and season > 1,
        }
        if len(_ANIME_MAPPING_CACHE) >= 250:
            oldest_key = min(_ANIME_MAPPING_CACHE, key=lambda key: _ANIME_MAPPING_CACHE[key][0])
            del _ANIME_MAPPING_CACHE[oldest_key]
        _ANIME_MAPPING_CACHE[cache_key] = (time.time(), metadata)
        metadata['episodeNumber'] = 1 if is_movie else (
            _absolute_episode(details, season, episode) if metadata['useAbsoluteEpisode'] else episode
        )
        return metadata
    except (requests.RequestException, ValueError, TypeError) as exc:
        print(f'Anime mapping lookup failed: {exc}')
        return None


def build_anime_servers(anime_meta, audio='sub', media_type='tv',
                        tmdb_id=None, season=1, episode=1):
    mode = 'dub' if audio == 'dub' else 'sub'
    episode_number = max(1, int((anime_meta or {}).get('episodeNumber') or (1 if media_type == 'movie' else episode)))
    servers = []
    providers = [
        ('MegaPlay', 'anilist', lambda anime_id: f'https://megaplay.buzz/stream/ani/{anime_id}/{episode_number}/{mode}'),
        ('VidNest', 'anilist', lambda anime_id: f'https://vidnest.fun/anime/{anime_id}/{episode_number}/{mode}'),
        ('AnimePahe', 'anilist', lambda anime_id: f'https://vidnest.fun/animepahe/{anime_id}/{episode_number}/{mode}'),
        ('VidPlus', 'anilist', lambda anime_id: f'https://player.vidplus.to/embed/anime/{anime_id}/{episode_number}?dub={"true" if mode == "dub" else "false"}'),
        ('VidLink', 'mal', lambda anime_id: f'https://vidlink.pro/anime/{anime_id}/{episode_number}/{mode}?fallback=true'),
    ]
    for name, id_type, url_builder in providers:
        anime_id = (anime_meta or {}).get('anilistId' if id_type == 'anilist' else 'malId')
        if anime_id:
            servers.append({'name': f'Server {len(servers) + 1} ({name} · {mode.upper()})', 'url': url_builder(anime_id)})
    if media_type == 'movie':
        fallback = [
            ('VidLink', f'https://vidlink.pro/movie/{tmdb_id}'),
            ('2Embed', f'https://www.2embed.cc/embed/{tmdb_id}'),
        ]
    else:
        fallback = [
            ('VidLink', f'https://vidlink.pro/tv/{tmdb_id}/{season}/{episode}'),
            ('2Embed', f'https://www.2embed.cc/embedtv/{tmdb_id}&s={season}&e={episode}'),
        ]
    for name, url in fallback:
        if len(servers) >= 3:
            break
        servers.append({'name': f'Fallback ({name})' if servers else f'Server 1 ({name})', 'url': url})
    return servers


def get_media_list(media_type="movie", category="popular", page=1, genre_id=None, keyword_id=None):
    if genre_id or keyword_id:
        params = {'page': page, 'sort_by': 'popularity.desc'}
        if genre_id:
            params['with_genres'] = genre_id
        if keyword_id:
            params['with_keywords'] = keyword_id
        url = f"{BASE_URL}/discover/{media_type}"
    elif category == "trending":
        url = f"{BASE_URL}/trending/{media_type}/week?page={page}"
    else:
        url = f"{BASE_URL}/{media_type}/{category}?page={page}"
        
    try:
        response = requests.get(url, headers=HEADERS, params=params if genre_id or keyword_id else None, timeout=12)
        if response.status_code == 200:
            return response.json().get('results', [])
    except Exception as e:
        print(f"Error fetching {category} {media_type}: {e}")
    return []

def get_media_details(media_type, tmdb_id):
    url = f"{BASE_URL}/{media_type}/{tmdb_id}"
    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error fetching details for {media_type} {tmdb_id}: {e}")
    return None

def get_media_credits(media_type, tmdb_id):
    """Fetch cast list for a movie or TV show."""
    url = f"{BASE_URL}/{media_type}/{tmdb_id}/credits"
    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get('cast', [])[:12]
    except Exception as e:
        print(f"Error fetching credits for {media_type} {tmdb_id}: {e}")
    return []

def get_media_recommendations(media_type, tmdb_id, page=1):
    """Fetch a page of TMDB recommendations for a movie or TV show."""
    url = f"{BASE_URL}/{media_type}/{tmdb_id}/recommendations?page={page}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return {
                'results': data.get('results', []),
                'total_pages': data.get('total_pages', 0),
            }
        print(f"TMDB returned {response.status_code} for recommendations for {media_type} {tmdb_id}")
    except (requests.RequestException, ValueError) as e:
        print(f"Error fetching recommendations for {media_type} {tmdb_id}: {e}")
    return None

def get_person_details(person_id):
    """Fetch details and filmography for a specific actor."""
    person_url = f"{BASE_URL}/person/{person_id}"
    credits_url = f"{BASE_URL}/person/{person_id}/combined_credits"
    
    person_data = None
    filmography = []
    
    try:
        p_res = requests.get(person_url, headers=HEADERS)
        if p_res.status_code == 200:
            person_data = p_res.json()
            
        c_res = requests.get(credits_url, headers=HEADERS)
        if c_res.status_code == 200:
            results = c_res.json().get('cast', [])
            filmography = sorted(results, key=lambda x: x.get('popularity', 0), reverse=True)
    except Exception as e:
        print(f"Error fetching person data for {person_id}: {e}")
        
    return person_data, filmography

def search_media(query):
    url = f"{BASE_URL}/search/multi?query={query}"
    try:
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            results = response.json().get('results', [])
            return [item for item in results if item.get('media_type') in ['movie', 'tv']]
    except Exception as e:
        print(f"Error searching media: {e}")
    return []