def navigation_genres(request):
    genre_sets = {
        'all': [
            ('action', 'Action'), ('adventure', 'Adventure'), ('animation', 'Animation'),
            ('comedy', 'Comedy'), ('crime', 'Crime'), ('documentary', 'Documentary'),
            ('drama', 'Drama'), ('family', 'Family'), ('fantasy', 'Fantasy'),
            ('mystery', 'Mystery'), ('romance', 'Romance'), ('scifi', 'Sci-Fi'),
            ('war', 'War'), ('western', 'Western'),
        ],
        'movie': [
            ('action', 'Action'), ('adventure', 'Adventure'), ('animation', 'Animation'),
            ('comedy', 'Comedy'), ('crime', 'Crime'), ('documentary', 'Documentary'),
            ('drama', 'Drama'), ('family', 'Family'), ('fantasy', 'Fantasy'),
            ('history', 'History'), ('horror', 'Horror'), ('music', 'Music'),
            ('mystery', 'Mystery'), ('romance', 'Romance'), ('scifi', 'Sci-Fi'),
            ('thriller', 'Thriller'), ('tvmovie', 'TV Movie'), ('war', 'War'),
            ('western', 'Western'),
        ],
        'tv': [
            ('action_adventure', 'Action & Adventure'), ('animation', 'Animation'),
            ('comedy', 'Comedy'), ('crime', 'Crime'), ('documentary', 'Documentary'),
            ('drama', 'Drama'), ('family', 'Family'), ('kids', 'Kids'),
            ('mystery', 'Mystery'), ('reality', 'Reality'), ('romance', 'Romance'),
            ('scifi_fantasy', 'Sci-Fi & Fantasy'), ('soap', 'Soap'),
            ('war_politics', 'War & Politics'), ('western', 'Western'),
        ],
        'anime': [
            ('action', 'Action'), ('adventure', 'Adventure'), ('comedy', 'Comedy'),
            ('crime', 'Crime'), ('drama', 'Drama'), ('fantasy', 'Fantasy'),
            ('isekai', 'Isekai'), ('mecha', 'Mecha'), ('mystery', 'Mystery'),
            ('romance', 'Romance'), ('scifi', 'Sci-Fi'), ('sliceoflife', 'Slice of Life'),
            ('sports', 'Sports'), ('supernatural', 'Supernatural'),
        ],
    }
    media_type = request.GET.get('type', 'all').lower()
    return {'navigation_genres': genre_sets.get(media_type, genre_sets['all'])}
