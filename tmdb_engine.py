"""Live movie and provider API, and feature-specific data preparation."""
import os
from time import monotonic, perf_counter

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from algorithms import merge_sort, hash_index, hash_lookup, dp_optimizer

load_dotenv()
BASE_URL = "https://api.themoviedb.org/3"
IMAGE_URL = "https://image.tmdb.org/t/p/"
COUNTRIES = {"IN": "India", "US": "USA", "GB": "United Kingdom",
             "CA": "Canada", "AU": "Australia", "JP": "Japan", "TW": "Taiwan"}
# These are sample prices, not current offers.
PLATFORM_PRICES = {"Netflix": 199, "Amazon Prime Video": 299, "JioHotstar": 149}
CACHE_TTL = 900
cache = {}
session = requests.Session()
session.mount("https://", HTTPAdapter(max_retries=Retry(
    total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)))


def get_data(endpoint, params=None):
    token = os.getenv("TMDB_ACCESS_TOKEN", "")
    if not token or token == "YOUR_TMDB_READ_ACCESS_TOKEN":
        raise requests.RequestException("TMDB token is not configured")
    key = (endpoint, tuple(merge_sort(list((params or {}).items()))))
    cached = hash_lookup(cache, key)
    if cached and monotonic() - cached[0] < CACHE_TTL:
        return cached[1]
    response = session.get(BASE_URL + endpoint, params=params,
                           headers={"Authorization": f"Bearer {token}", "accept": "application/json"},
                           timeout=(5, 15))
    response.raise_for_status()
    data = response.json()
    if len(cache) >= 1000:
        cache.clear()
    cache[key] = (monotonic(), data)
    return data


def movie_records(data):
    return [{"id": m["id"], "title": m["title"], "rating": m.get("vote_average", 0),
             "release_date": m.get("release_date", ""), "overview": m.get("overview", ""),
             "poster": IMAGE_URL + "w500" + m["poster_path"] if m.get("poster_path") else None,
             "backdrop": IMAGE_URL + "w1280" + m["backdrop_path"] if m.get("backdrop_path") else None}
            for m in data.get("results", [])]


def search_movies(query):
    query = query.strip()
    return movie_records(get_data("/search/movie", {"query": query, "include_adult": "false"})) if query else []


def get_trending_movies():
    return movie_records(get_data("/trending/movie/week"))


def get_country_availability(movie_id, country):
    data = get_data(f"/movie/{int(movie_id)}/watch/providers")
    region = data.get("results", {}).get(country.upper(), {})
    return {"subscription": region.get("flatrate", []), "rent": region.get("rent", []),
            "buy": region.get("buy", []), "free": region.get("free", []),
            "ads": region.get("ads", []), "link": region.get("link", "")}


def pick_movie(title):
    movies = search_movies(title)
    if not movies:
        return None
    index = hash_index(movies, key=lambda m: m["title"].casefold())
    return hash_lookup(index, title.casefold()) or movies[0]


def unique_names(names):
    return list(hash_index([n.strip() for n in names if n.strip()], key=str.casefold).values())


def subscriptions(movie_id, country):
    providers = get_country_availability(movie_id, country)["subscription"]
    return list(hash_index([p["provider_name"] for p in providers]).values())


def bulk_search(movie_names, country):
    start = perf_counter()
    results = []
    for name in unique_names(movie_names):
        try:
            movie = pick_movie(name)
            if movie is None:
                results.append({"title": name, "rating": 0, "providers": [], "status": "Movie not found"})
                continue
            providers = subscriptions(movie["id"], country)
            results.append({**movie, "providers": providers,
                            "status": "Available" if providers else "No subscription availability reported"})
        except (requests.RequestException, ValueError, KeyError):
            results.append({"title": name, "rating": 0, "providers": [], "status": "Request failed"})
    records = merge_sort(results, key=lambda r: r["rating"], reverse=True)
    return {"country": country, "total_movies": len(records), "movies": records,
            "execution_time": round(perf_counter() - start, 4)}


def compare_global_availability(movie_name, countries):
    start = perf_counter()
    movie = pick_movie(movie_name)
    if movie is None:
        return {"error": "Movie not found."}
    records, unique_platforms = [], set()
    for country in dict.fromkeys(countries):
        try:
            providers = subscriptions(movie["id"], country)
            unique_platforms.update(providers)
            status = "Available" if providers else "No subscription providers reported"
        except (requests.RequestException, ValueError, KeyError):
            providers, status = [], "Request failed"
        records.append({"country_code": country, "country_name": COUNTRIES[country],
                        "providers": providers, "provider_count": len(providers), "status": status})
    ranked = merge_sort(records, key=lambda r: (r["status"] != "Request failed", r["provider_count"]),
                        reverse=True)
    return {"movie": movie, "countries": ranked, "country_map": hash_index(records, key=lambda r: r["country_code"]),
            "total_countries": len(records), "available_countries": sum(r["status"] == "Available" for r in records),
            "failed_countries": sum(r["status"] == "Request failed" for r in records),
            "unique_platforms": merge_sort(list(unique_platforms)), "execution_time": round(perf_counter() - start, 4)}


def optimize_live_movies(movie_names, country="IN"):
    start = perf_counter()
    movies, mapping, failed, unpriced = {}, {}, [], set()
    for name in unique_names(movie_names):
        try:
            movie = pick_movie(name)
            if movie is None:
                failed.append({"title": name, "reason": "Movie not found"})
                continue
            providers = subscriptions(movie["id"], country)
            movies[movie["id"]] = movie["title"]
            for platform in providers:
                if platform in PLATFORM_PRICES:
                    mapping.setdefault(platform, set()).add(movie["id"])
                else:
                    unpriced.add(platform)
        except (requests.RequestException, ValueError, KeyError):
            failed.append({"title": name, "reason": "Availability request failed"})
    fetch_time = perf_counter() - start

    # Use movie IDs internally so different movies with the same title remain distinct.
    start = perf_counter()
    result = dp_optimizer(list(movies), mapping, PLATFORM_PRICES)
    result["execution_time"] = perf_counter() - start
    result["uncovered_movies"] = [movies[m] for m in result["uncovered_movies"]]
    return {"country": country, "movies": list(movies.values()), "total_movies": len(movies),
            "failed_movies": failed, "unpriced_platforms": merge_sort(list(unpriced)),
            "platform_movies": {p: merge_sort([movies[m] for m in ids]) for p, ids in mapping.items()},
            "dynamic_programming": result, "fetch_time": round(fetch_time, 4),
            "price_type": "Illustrative monthly prices in INR"}
