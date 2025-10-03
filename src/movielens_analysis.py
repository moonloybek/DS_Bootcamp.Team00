import csv
import os
import pandas as pd

# -----------------------
# Ratings
# -----------------------
class Ratings:
    """Handle ratings.csv (userId,movieId,rating,timestamp)."""
    def __init__(self, filepath, limit=1000):
        self.filepath = filepath
        self._limit = limit
        self.data = self._load(limit)

    def _load(self, limit):
        rows = []
        try:
            with open(self.filepath, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    try:
                        rows.append({
                            'userId': int(row['userId']),
                            'movieId': int(row['movieId']),
                            'rating': float(row['rating']),
                            'timestamp': int(row['timestamp']) if row.get('timestamp', '').strip() != '' else None
                        })
                    except Exception:
                        continue
        except Exception as e:
            raise RuntimeError("Failed to load ratings: %s" % e)
        return rows

    def count_ratings(self):
        """Return number of parsed rating rows (int)."""
        return len(self.data)

    def average_rating_for_movie(self, movie_id):
        """Return float average rating or None if no ratings."""
        vals = [r['rating'] for r in self.data if r['movieId'] == movie_id]
        return sum(vals) / len(vals) if vals else None

    def ratings_by_user(self, user_id):
        """Return list of rating dicts for user (may be empty)."""
        return [r for r in self.data if r['userId'] == user_id]

    def top_n_movies(self, n=10, min_ratings=1):
        """Return list of tuples (movieId, avg_rating, count) sorted by avg desc then count desc."""
        stats = {}
        for r in self.data:
            stats.setdefault(r['movieId'], []).append(r['rating'])
        out = []
        for mid, vals in stats.items():
            cnt = len(vals)
            if cnt < min_ratings:
                continue
            out.append((mid, sum(vals)/cnt, cnt))
        out.sort(key=lambda x: (x[1], x[2]), reverse=True)
        return out[:n]


# -----------------------
# Tags
# -----------------------
class Tags:
    """Handle tags.csv (userId,movieId,tag,timestamp)."""
    def __init__(self, filepath, limit=1000):
        self.filepath = filepath
        self._limit = limit
        self.data = self._load(limit)

    def _load(self, limit):
        rows = []
        try:
            with open(self.filepath, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    try:
                        rows.append({
                            'userId': int(row['userId']),
                            'movieId': int(row['movieId']),
                            'tag': row.get('tag', ''),
                            'timestamp': int(row['timestamp']) if row.get('timestamp', '').strip() != '' else None
                        })
                    except Exception:
                        continue
        except Exception as e:
            raise RuntimeError("Failed to load tags: %s" % e)
        return rows

    def tags_for_movie(self, movie_id):
        """Return list[str] of tags (may contain duplicates)."""
        return [t['tag'] for t in self.data if t['movieId'] == movie_id]

    def movies_with_tag(self, tag_substr):
        """Return sorted list[int] of movieIds that have a tag containing tag_substr (case-insensitive)."""
        if not tag_substr:
            return []
        ts = tag_substr.lower()
        res = {rec['movieId'] for rec in self.data if ts in rec.get('tag', '').lower()}
        return sorted(res)


# -----------------------
# Movies
# -----------------------
class Movies:
    """Handle movies.csv (movieId,title,genres)."""
    def __init__(self, filepath, limit=1000):
        self.filepath = filepath
        self._limit = limit
        self.data = self._load(limit)

    def _load(self, limit):
        rows = []
        try:
            with open(self.filepath, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    try:
                        genres = row.get('genres', '').split('|') if row.get('genres') else []
                        rows.append({
                            'movieId': int(row['movieId']),
                            'title': row.get('title', ''),
                            'genres': genres
                        })
                    except Exception:
                        continue
        except Exception as e:
            raise RuntimeError("Failed to load movies: %s" % e)
        return rows

    def title_for(self, movie_id):
        """Return title (str) or empty string if not found."""
        for m in self.data:
            if m['movieId'] == movie_id:
                return m.get('title', '')
        return ''

    def movies_with_genre(self, genre):
        """Return sorted list[int] of movieIds whose genres (exact match)."""
        if not genre:
            return []
        key = genre.lower()
        return sorted([m['movieId'] for m in self.data if any(g.lower() == key for g in m.get('genres', []))])

    def all_titles(self):
        """Return list of (movieId, title) sorted by movieId."""
        return sorted([(m['movieId'], m.get('title', '')) for m in self.data], key=lambda x: x[0])


# -----------------------
# Links
# -----------------------
class Links:
    """Handle links.csv (movieId,imdbId,tmdbId)."""
    def __init__(self, filepath, limit=1000):
        self.filepath = filepath
        self._limit = limit
        self.data = self._load(limit)

    def _load(self, limit):
        rows = []
        try:
            with open(self.filepath, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    try:
                        imdb = row.get('imdbId', '')
                        imdb_str = imdb.zfill(7) if imdb and imdb.isdigit() else imdb
                        rows.append({
                            'movieId': int(row['movieId']),
                            'imdbId': imdb_str if imdb_str else None,
                            'tmdbId': row.get('tmdbId') if row.get('tmdbId', '') else None
                        })
                    except Exception:
                        continue
        except Exception as e:
            raise RuntimeError("Failed to load links: %s" % e)
        return rows

    def link_for(self, movie_id):
        """Return dict {'imdbId': str|None, 'tmdbId': str|None}."""
        for r in self.data:
            if r['movieId'] == movie_id:
                return {'imdbId': r.get('imdbId'), 'tmdbId': r.get('tmdbId')}
        return {'imdbId': None, 'tmdbId': None}

    def movies_with_imdb(self):
        """Return sorted list[int] of movieIds that have an imdbId."""
        return sorted([r['movieId'] for r in self.data if r.get('imdbId')])


# -----------------------
# Helper function
# -----------------------
def top_movies_with_titles(ratings_obj, movies_obj, n=10, min_ratings=1):
    stats = {}
    for r in ratings_obj.data:
        stats.setdefault(r['movieId'], []).append(r['rating'])
    out = []
    for mid, vals in stats.items():
        cnt = len(vals)
        if cnt < min_ratings:
            continue
        out.append((mid, sum(vals)/cnt, cnt))
    out.sort(key=lambda x: (x[1], x[2]), reverse=True)
    result = []
    for mid, avg, cnt in out[:n]:
        title = movies_obj.title_for(mid)
        result.append({'movieId': mid, 'title': title, 'avg_rating': avg, 'count': cnt})
    return result


# -----------------------
# High-level MovieLens class with bonus methods
# -----------------------
class MovieLens:
    def __init__(self, ratings_path="src/ratings.csv", movies_path="src/movies.csv"):
        self.ratings = pd.read_csv(ratings_path)
        self.movies = pd.read_csv(movies_path)

    def average_ratings(self):
        avg = self.ratings.groupby("movieId")["rating"].mean().reset_index(name="avg_rating")
        count = self.ratings.groupby("movieId")["rating"].count().reset_index(name="count")
        return avg.merge(count, on="movieId")

    def top_movies(self, n=10, min_ratings=50):
        stats = self.average_ratings()
        stats = stats[stats["count"] >= min_ratings]
        return stats.merge(self.movies, on="movieId").sort_values(by="avg_rating", ascending=False).head(n)

    def most_rated(self, n=10):
        stats = self.average_ratings().merge(self.movies, on="movieId")
        return stats.sort_values(by="count", ascending=False).head(n)

    def most_controversial_movies(self, n=10, min_ratings=50):
        """Movies with highest rating variance."""
        var_stats = self.ratings.groupby("movieId")["rating"].var().reset_index(name="variance")
        count = self.ratings.groupby("movieId")["rating"].count().reset_index(name="count")
        stats = var_stats.merge(count, on="movieId")
        stats = stats[stats["count"] >= min_ratings]
        return stats.merge(self.movies, on="movieId").sort_values(by="variance", ascending=False).head(n)

    def active_users(self, n=10):
        """Users with the most ratings."""
        users = self.ratings.groupby("userId")["rating"].count().reset_index(name="count")
        return users.sort_values(by="count", ascending=False).head(n)

    def popular_over_time(self, movie_title):
        movie = self.movies[self.movies["title"].str.contains(movie_title, case=False, regex=False)]
        if movie.empty:
            return None
        movie_id = movie.iloc[0]["movieId"]
        subset = self.ratings[self.ratings["movieId"] == movie_id].copy()
        subset["timestamp"] = pd.to_datetime(subset["timestamp"], unit="s")
        return subset.groupby(subset["timestamp"].dt.to_period("Y"))["rating"].mean()

    def user_preferences(self, user_id):
        merged = self.ratings[self.ratings["userId"] == user_id].merge(self.movies, on="movieId")
        return merged.sort_values(by="rating", ascending=False)

    def genre_stats(self):
        stats = self.average_ratings().merge(self.movies, on="movieId")
        genres = stats["genres"].str.split("|").explode()
        return stats.assign(genre=genres).groupby("genre").agg(
            avg_rating=("avg_rating", "mean"),
            count=("count", "sum")
        ).sort_values(by="avg_rating", ascending=False)

    def recommend_similar(self, movie_title, n=5):
        movie = self.movies[self.movies["title"].str.contains(movie_title, case=False, regex=False)]
        if movie.empty:
            return None
        movie_id = movie.iloc[0]["movieId"]
        avg = self.average_ratings()
        target = avg.loc[avg["movieId"] == movie_id, "avg_rating"].values[0]
        avg["diff"] = (avg["avg_rating"] - target).abs()
        return avg.merge(self.movies, on="movieId").query("movieId != @movie_id").sort_values("diff").head(n)


# -----------------------
# Tests
# -----------------------
class Tests:
    def test_ratings_count_type(self):
        r = Ratings("src/ratings.csv", limit=100)
        assert isinstance(r.count_ratings(), int)

    def test_average_rating_for_movie(self):
        r = Ratings("src/ratings.csv", limit=50)
        if r.data:
            mid = r.data[0]['movieId']
            vals = [rec['rating'] for rec in r.data if rec['movieId'] == mid]
            expected = sum(vals)/len(vals)
            assert abs(r.average_rating_for_movie(mid) - expected) < 1e-6

    def test_top_movies_sorted(self):
        r = Ratings("src/ratings.csv", limit=200)
        top = r.top_n_movies(n=5, min_ratings=1)
        avgs = [t[1] for t in top]
        assert avgs == sorted(avgs, reverse=True)

    def test_tags_for_movie(self):
        t = Tags("src/tags.csv", limit=100)
        assert isinstance(t.tags_for_movie(1), list)

    def test_movies_with_genre(self):
        m = Movies("src/movies.csv", limit=200)
        res = m.movies_with_genre('Comedy')
        for mid in res:
            assert isinstance(mid, int)

    def test_links_structure(self):
        l = Links("src/links.csv", limit=100)
        if l.data:
            mid = l.data[0]['movieId']
            link = l.link_for(mid)
            assert 'imdbId' in link and 'tmdbId' in link
