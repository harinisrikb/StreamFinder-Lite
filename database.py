"""SQLite storage, sample licenses, watchlist and licensing operations."""
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import date
from time import perf_counter
from algorithms import merge_sort, hash_index, IntervalTree

DB_PATH = Path(__file__).resolve().parent / "streamfinder.db"

SAMPLE_LICENSES = [
    (157336, 'Interstellar', 'IN', 'Netflix', '2026-01-01', '2026-12-31', 1),
    (157336, 'Interstellar', 'IN', 'Amazon Prime Video', '2026-01-01', '2026-09-30', 1),
    (157336, 'Interstellar', 'IN', 'JioHotstar', '2026-05-01', '2027-04-30', 1),
    (157336, 'Interstellar', 'US', 'Netflix', '2026-03-01', '2027-02-28', 1),
    (157336, 'Interstellar', 'US', 'Paramount Plus', '2026-06-01', '2027-05-31', 1),
    (27205, 'Inception', 'IN', 'Netflix', '2026-02-01', '2026-12-31', 1),
    (27205, 'Inception', 'IN', 'Amazon Prime Video', '2026-04-01', '2027-03-31', 1),
    (27205, 'Inception', 'IN', 'JioHotstar', '2027-01-01', '2027-12-31', 1),
    (438631, 'Dune', 'IN', 'Netflix', '2026-01-01', '2026-08-31', 1),
    (438631, 'Dune', 'IN', 'Amazon Prime Video', '2026-07-01', '2027-06-30', 1),
    (872585, 'Oppenheimer', 'IN', 'JioHotstar', '2026-03-01', '2027-02-28', 1),
    (872585, 'Oppenheimer', 'IN', 'Amazon Prime Video', '2027-01-01', '2027-12-31', 1),
    (157336, 'Interstellar', 'GB', 'Netflix', '2026-04-01', '2027-03-31', 1),
    (157336, 'Interstellar', 'CA', 'Paramount Plus', '2026-02-01', '2027-01-31', 1),
    (157336, 'Interstellar', 'AU', 'Netflix', '2026-06-01', '2027-05-31', 1),
    (157336, 'Interstellar', 'JP', 'Amazon Prime Video', '2026-01-01', '2026-12-31', 1),
    (157336, 'Interstellar', 'TW', 'Netflix', '2026-08-01', '2027-07-31', 1),
]

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with closing(get_connection()) as conn, conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS licenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL, movie_title TEXT NOT NULL,
                country TEXT NOT NULL, platform TEXT NOT NULL,
                start_date TEXT NOT NULL, end_date TEXT NOT NULL,
                is_simulated INTEGER NOT NULL DEFAULT 1,
                CHECK (start_date <= end_date),
                UNIQUE (movie_id, country, platform, start_date, end_date)
            );
            CREATE TABLE IF NOT EXISTS watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL, movie_title TEXT NOT NULL,
                poster TEXT, rating REAL, country TEXT NOT NULL,
                added_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (movie_id, country)
            );
            CREATE INDEX IF NOT EXISTS idx_license_search
            ON licenses (movie_id, country, start_date);
        """)
        conn.executemany("""
            INSERT OR IGNORE INTO licenses
            (movie_id, movie_title, country, platform, start_date, end_date, is_simulated)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, SAMPLE_LICENSES)


def add_to_watchlist(movie_id, movie_title, poster, rating, country):
    with closing(get_connection()) as conn, conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO watchlist
            (movie_id, movie_title, poster, rating, country)
            VALUES (?, ?, ?, ?, ?)
        """, (movie_id, movie_title, poster, rating, country))
        added = cursor.rowcount > 0
    return {"success": added, "message": "Movie added successfully." if added
            else "Movie already in watchlist."}


def remove_from_watchlist(movie_id, country):
    with closing(get_connection()) as conn, conn:
        cursor = conn.execute("DELETE FROM watchlist WHERE movie_id=? AND country=?",
                              (movie_id, country))
        removed = cursor.rowcount > 0
    return {"success": removed, "message": "Movie removed successfully." if removed
            else "Movie not found."}


def get_saved_movie_keys():
    with closing(get_connection()) as conn:
        rows = conn.execute("SELECT movie_id, country FROM watchlist").fetchall()
    return hash_index([(r["movie_id"], r["country"]) for r in rows])


def get_watchlist(country="ALL", sort_by="recent", query=""):
    start = perf_counter()
    with closing(get_connection()) as conn:
        rows = conn.execute("""
            SELECT * FROM watchlist
            WHERE (? = 'ALL' OR country = ?)
            AND instr(lower(movie_title), lower(?)) > 0
        """, (country, country, query.strip())).fetchall()
    records = [dict(row) for row in rows]
    keys = {"rating": lambda r: r["rating"] or 0,
            "title": lambda r: r["movie_title"].casefold(),
            "recent": lambda r: (r["added_at"], r["id"])}
    records = merge_sort(records, key=keys[sort_by], reverse=sort_by != "title")
    return {"movies": records, "total_movies": len(records),
            "total_regions": len({r["country"] for r in records}),
            "execution_time": perf_counter() - start, "sort_algorithm": "Merge Sort"}


def analyze_licensing(movie_title, country, selected_date=None):
    day = date.fromisoformat(selected_date) if selected_date else date.today()
    with closing(get_connection()) as conn:
        records = [dict(row) for row in conn.execute("""
            SELECT * FROM licenses WHERE lower(movie_title)=lower(?) AND country=?
        """, (movie_title.strip(), country)).fetchall()]
    start = perf_counter()
    tree = IntervalTree(records)
    build_time = perf_counter() - start
    start = perf_counter()
    active = tree.search(day, day)
    query_time = perf_counter() - start
    active_ids = {r["id"] for r in active}
    counts = {"Active": len(active), "Upcoming": 0, "Expired": 0}
    timeline = []
    for r in merge_sort(records, key=lambda r: r["start_date"]):
        if r["id"] in active_ids:
            status = "Active"
        elif date.fromisoformat(r["start_date"]) > day:
            status = "Upcoming"
            counts[status] += 1
        else:
            status = "Expired"
            counts[status] += 1
        timeline.append({**r, "status": status})

    # Earliest expiration among active matches; ordinary minimum aggregation.
    nearest = min(active, key=lambda r: (r["end_date"], r["id"]), default=None)
    expiry = None
    if nearest:
        end = date.fromisoformat(nearest["end_date"])
        expiry = {"platform": nearest["platform"], "expiry_date": end.isoformat(),
                  "days_remaining": (end - day).days}
    return {
        "movie": movie_title, "country": country, "selected_date": day.isoformat(),
        "total_licenses": len(records), "active_licenses": counts["Active"],
        "expired_licenses": counts["Expired"], "upcoming_licenses": counts["Upcoming"],
        "nearest_expiration": expiry, "timeline": timeline,
        "algorithm_analysis": {"tree_build_time": build_time, "interval_tree_time": query_time},
        "data_type": "Simulated licensing records"
    }


if __name__ == "__main__":
    initialize_database()
    print("Database initialized with simulated licensing records:", DB_PATH)
