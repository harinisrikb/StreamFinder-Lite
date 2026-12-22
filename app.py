"""Flask routes for the seven StreamFinder Lite pages."""
from threading import Lock
from flask import Flask, jsonify, render_template, request
import requests

from database import (initialize_database, add_to_watchlist, remove_from_watchlist,
                      get_watchlist, get_saved_movie_keys, analyze_licensing)
from tmdb_engine import (COUNTRIES, search_movies, get_trending_movies,
                         get_country_availability, bulk_search,
                         compare_global_availability, optimize_live_movies)
from benchmark import run_benchmarks

app = Flask(__name__)
initialize_database()
benchmark_lock = Lock()


def error(message, status=400):
    return jsonify({"error": message}), status


def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def valid_country(country):
    return isinstance(country, str) and country in COUNTRIES


@app.route("/")
@app.route("/bulk")
@app.route("/global")
@app.route("/optimizer")
@app.route("/licensing")
@app.route("/watchlist")
@app.route("/analysis")
def page():
    name = request.path.strip("/") or "index"
    return render_template(name + ".html", countries=COUNTRIES)


@app.get("/api/search")
def movie_search():
    try:
        return jsonify(search_movies(request.args.get("query", "").strip()))
    except requests.RequestException:
        return error("Unable to connect to TMDB. Try again.", 503)


@app.get("/api/trending")
def trending():
    try:
        return jsonify(get_trending_movies())
    except requests.RequestException:
        return error("Unable to load trending movies.", 503)


@app.get("/api/availability/<int:movie_id>")
def availability(movie_id):
    country = request.args.get("country", "IN").upper()
    if not valid_country(country):
        return error("Invalid country")
    try:
        return jsonify(get_country_availability(movie_id, country))
    except requests.RequestException:
        return error("Unable to retrieve availability.", 503)


def movie_list(data):
    names = data.get("movies", [])
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return None
    return [n.strip() for n in names if n.strip()]


@app.post("/api/bulk-search")
def bulk_api():
    data = body()
    names = movie_list(data)
    country = data.get("country", "IN")
    if not names or len(names) > 20:
        return error("Enter between 1 and 20 movie names.")
    if not valid_country(country):
        return error("Invalid country.")
    return jsonify(bulk_search(names, country))


@app.post("/api/global-availability")
def global_api():
    data = body()
    movie = data.get("movie", "")
    countries = data.get("countries", list(COUNTRIES))
    if not isinstance(movie, str) or not movie.strip():
        return error("Please enter a movie name.")
    if not isinstance(countries, list) or not countries or not all(map(valid_country, countries)):
        return error("Select valid countries.")
    try:
        return jsonify(compare_global_availability(movie.strip(), countries))
    except requests.RequestException:
        return error("Unable to retrieve global availability.", 503)


@app.post("/api/optimize")
def optimize_api():
    data = body()
    movies = movie_list(data)
    if not movies:
        return error("Enter at least one movie")
    if len(movies) > 20:
        return error("Maximum 20 movies allowed")
    if data.get("country", "IN") != "IN":
        return error("Currently supports India only")
    return jsonify(optimize_live_movies(movies))


@app.post("/api/licensing")
def licensing_api():
    data = body()
    movie, country, selected = data.get("movie"), data.get("country", "IN"), data.get("date")
    if not isinstance(movie, str) or not movie.strip():
        return error("Please enter a movie title.")
    if not valid_country(country):
        return error("Invalid country.")
    if selected is not None and not isinstance(selected, str):
        return error("Invalid date format.")
    try:
        return jsonify(analyze_licensing(movie.strip(), country, selected))
    except ValueError:
        return error("Invalid date. Use YYYY-MM-DD.")


@app.get("/api/watchlist")
def watchlist_api():
    country, sort_by = request.args.get("country", "ALL").upper(), request.args.get("sort", "recent")
    if country != "ALL" and not valid_country(country):
        return error("Invalid country.")
    if sort_by not in ("recent", "rating", "title"):
        return error("Invalid sorting option.")
    return jsonify(get_watchlist(country, sort_by, request.args.get("query", "")))


@app.post("/api/watchlist/add")
@app.post("/api/watchlist/remove")
def watchlist_change():
    data = body()
    movie_id, country = data.get("movie_id"), data.get("country", "IN")
    if type(movie_id) is not int or movie_id <= 0:
        return error("Invalid movie ID.")
    if not valid_country(country):
        return error("Invalid country.")
    if request.path.endswith("/remove"):
        result = remove_from_watchlist(movie_id, country)
        return jsonify(result), 200 if result["success"] else 404

    title, poster = data.get("movie_title", ""), data.get("poster") or ""
    if not isinstance(title, str) or not title.strip():
        return error("Movie title is required.")
    if not isinstance(poster, str):
        return error("Invalid poster.")
    try:
        rating = float(data.get("rating") or 0)
        if not 0 <= rating <= 10:
            raise ValueError
    except (ValueError, TypeError):
        return error("Invalid rating.")
    result = add_to_watchlist(movie_id, title.strip(), poster, rating, country)
    return jsonify(result), 201 if result["success"] else 409


@app.get("/api/watchlist/keys")
def watchlist_keys():
    keys = get_saved_movie_keys()
    return jsonify({"saved_movies": [{"movie_id": movie_id, "country": country} for movie_id, country in keys],
                    "total": len(keys)})


@app.get("/api/analysis")
def analysis_api():
    if not benchmark_lock.acquire(blocking=False):
        return error("A benchmark is already running. Please try again.", 429)
    try:
        return jsonify(run_benchmarks())
    finally:
        benchmark_lock.release()


@app.errorhandler(500)
def internal_error(exc):
    if request.path.startswith("/api/"):
        return error("An internal error occurred. Please try again.", 500)
    return "An internal error occurred.", 500


if __name__ == "__main__":
    # Use a separate port, so the original StreamFinder can run on 5000.
    app.run(host="127.0.0.1", port=5001, debug=False)
