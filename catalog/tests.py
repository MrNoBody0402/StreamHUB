from django.test import TestCase
from unittest.mock import patch
from .services import build_anime_servers, is_anime_media, resolve_anime_mapping


class WatchPageTests(TestCase):
    @patch('catalog.views.get_media_recommendations')
    @patch('catalog.views.get_media_credits')
    @patch('catalog.views.get_media_details')
    def test_watch_page_shows_cast_under_player_and_related_titles(
        self, get_details, get_credits, get_recommendations
    ):
        get_details.return_value = {
            'id': 123,
            'title': 'Featured Movie',
            'overview': 'A test synopsis.',
            'poster_path': '/featured.jpg',
            'vote_average': 8.0,
        }
        get_credits.return_value = [
            {
                'id': 456,
                'name': 'Test Actor',
                'character': 'Lead',
                'profile_path': None,
            }
        ]
        get_recommendations.return_value = {
            'results': [
                {
                    'id': 789,
                    'title': 'Related Movie',
                    'poster_path': '/related.jpg',
                    'vote_average': 7.5,
                }
            ],
            'total_pages': 1,
        }

        response = self.client.get('/watch/movie/123/')

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('Cast & Characters', content)
        self.assertIn('Test Actor', content)
        self.assertIn('Related Movie', content)
        self.assertLess(content.index('video-player'), content.index('cast-heading'))
        self.assertIn('"media_type": "movie"', content)
        self.assertIn('"title": "Featured Movie"', content)


class RecommendationsApiTests(TestCase):
    @patch('catalog.views.get_media_recommendations')
    def test_returns_paginated_recommendations_for_media_type(self, get_recommendations):
        get_recommendations.return_value = {
            'results': [
                {
                    'id': 789,
                    'title': 'Related Movie',
                    'poster_path': '/related.jpg',
                    'vote_average': 7.5,
                    'release_date': '2024-01-01',
                }
            ],
            'total_pages': 3,
        }

        response = self.client.get('/api/recommendations/movie/123/?page=2')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'results': [
                {
                    'id': 789,
                    'title': 'Related Movie',
                    'media_type': 'movie',
                    'poster_path': '/related.jpg',
                    'vote_average': 7.5,
                    'release_date': '2024-01-01',
                }
            ],
            'has_more': True,
        })
        get_recommendations.assert_called_once_with('movie', 123, 2)

    def test_rejects_invalid_page_number(self):
        response = self.client.get('/api/recommendations/tv/123/?page=invalid')

        self.assertEqual(response.status_code, 400)


class AnimeBrowserFeatureTests(TestCase):
    @patch('catalog.views.get_anime_catalog')
    def test_anime_route_renders_browser_catalog_and_preserves_filters(self, get_catalog):
        get_catalog.return_value = {
            'mode': 'anime-genre',
            'anime_movies': [{
                'id': 456,
                'title': 'Example Anime',
                'poster_path': '/example.jpg',
                'media_type': 'movie',
            }],
            'anime_shows': [],
        }

        response = self.client.get('/?type=anime&subtype=tv&genre=isekai&page=2')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'catalog/anime.html')
        self.assertContains(response, 'Anime Genres')
        self.assertContains(response, 'All Anime')
        self.assertContains(response, 'Example Anime')
        self.assertContains(response, '/watch/movie/456/')
        get_catalog.assert_called_once_with('isekai', 'tv', 2)

    @patch('catalog.views.get_media_list', return_value=[])
    def test_tv_only_genre_does_not_load_unfiltered_movies(self, get_media_list):
        response = self.client.get('/?genre=kids')

        self.assertEqual(response.status_code, 200)
        get_media_list.assert_called_once_with(
            media_type='tv',
            page=1,
            genre_id=10762,
            keyword_id=None,
        )

    @patch('catalog.views.get_anime_catalog')
    def test_anime_home_renders_featured_movie_without_tv_name(self, get_catalog):
        get_catalog.return_value = {
            'mode': 'anime',
            'hero_item': {
                'id': 987,
                'title': 'Featured Anime Film',
                'backdrop_path': '/backdrop.jpg',
            },
            'hero_type': 'movie',
            'anime_movies': [],
            'anime_shows': [],
        }

        response = self.client.get('/?type=anime')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Featured Anime Film')
        self.assertContains(response, '/watch/movie/987/')

    @patch('catalog.views.build_anime_servers')
    @patch('catalog.views.resolve_anime_mapping')
    @patch('catalog.views.is_anime_media', return_value=True)
    @patch('catalog.views.get_media_recommendations', return_value=None)
    @patch('catalog.views.get_media_credits', return_value=[])
    @patch('catalog.views.get_media_details')
    def test_anime_watch_uses_requested_audio_and_browser_player_controls(
        self, get_details, _get_credits, _get_recommendations, _is_anime,
        resolve_mapping, build_servers
    ):
        get_details.return_value = {
            'id': 123,
            'name': 'Anime Series',
            'seasons': [{'season_number': 1, 'episode_count': 12}],
        }
        resolve_mapping.return_value = {'anilistId': 42, 'episodeNumber': 2}
        build_servers.side_effect = [
            [{'name': 'SUB Server', 'url': 'https://example.test/sub'}],
            [{'name': 'DUB Server', 'url': 'https://example.test/dub'}],
        ]

        response = self.client.get('/watch/tv/123/?season=1&episode=2&audio=dub')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'DUB Server')
        self.assertContains(response, 'id="wide-mode-btn"')
        self.assertContains(response, 'id="player-fullscreen-btn"')
        self.assertContains(response, 'id="anime-dub-btn"')
        self.assertContains(response, '"is_anime": true')
        self.assertEqual(
            [call.args[1] for call in build_servers.call_args_list],
            ['sub', 'dub'],
        )

    def test_anime_detection_requires_animation_and_japanese_origin(self):
        self.assertTrue(is_anime_media({
            'genres': [{'id': 16, 'name': 'Animation'}],
            'original_language': 'ja',
        }))
        self.assertFalse(is_anime_media({
            'genres': [{'id': 18, 'name': 'Drama'}],
            'original_language': 'ja',
        }))

    def test_anime_servers_apply_selected_audio_and_mapped_episode(self):
        servers = build_anime_servers(
            {'anilistId': 99, 'episodeNumber': 16},
            audio='dub',
            media_type='tv',
            tmdb_id=123,
            season=2,
            episode=4,
        )

        self.assertIn('/99/16/dub', servers[0]['url'])
        self.assertIn('dub=true', servers[3]['url'])

    @patch('catalog.services._query_anilist')
    def test_anime_mapping_selects_matching_anilist_title(self, query_anilist):
        query_anilist.return_value = [{
            'id': 99,
            'idMal': 77,
            'format': 'MOVIE',
            'episodes': 1,
            'popularity': 1000,
            'startDate': {'year': 2024},
            'title': {'english': 'Example Anime Film', 'romaji': 'Example Anime Film'},
        }]

        mapping = resolve_anime_mapping({
            'id': 654321,
            'title': 'Example Anime Film',
            'release_date': '2024-01-01',
        }, 'movie')

        self.assertEqual(mapping['anilistId'], 99)
        self.assertEqual(mapping['malId'], 77)
        self.assertEqual(mapping['episodeNumber'], 1)
