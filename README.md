# StreamFinder Lite

A simplified Design and Analysis of Algorithms (DAA) project for finding movies,
comparing regional streaming availability, and optimizing subscriptions.

This is a separate version of StreamFinder. It retains the original site's seven
pages and dark visual theme, but replaces the redundant algorithm implementations
and the large comparison dashboard with four focused techniques.

## Run on Windows

Python 3.12 is recommended. Open Command Prompt inside this extracted project.

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```

Replace the placeholder value with your own TMDB API **Read Access Token** and
save the file. Do not share or commit the private `.env` file. The database and
17 sample licensing records are initialized automatically on application startup.

```cmd
python app.py
```

Open **http://127.0.0.1:5001**. Port 5001 is intentional: the original project
can continue running on port 5000.

If your previous Lite virtual environment already exists at
`D:\STREAMFINDER-LITE\.venv`, you may use its Python executable instead of
installing packages again. Copy your private configuration locally from the
original working project; never publish the token.

```cmd
copy "D:\OTT-DSAA-ENGINE\.env" .env
D:\STREAMFINDER-LITE\.venv\Scripts\python.exe app.py
```

## Four core techniques

| Technique | Real application | Time complexity | Auxiliary space |
|---|---|---|---|
| Merge Sort | Sort watchlist and bulk results, rank countries, prepare the interval tree | O(n log n) | O(n) |
| Hashing (dictionary/set) | Exact title or ID lookup, cache and duplicate handling | O(1) average per prepared lookup; O(n) worst case; O(n) average index construction | O(n) index |
| Dynamic Programming with Bitmasking | Minimize subscription cost for full coverage; otherwise maximize coverage then minimize cost | O(pn + p² × 2ⁿ) upper bound for this implementation | O(p × 2ⁿ) upper bound |
| Interval Tree | Find all licensing intervals overlapping a selected date | O(n log n) construction; O(n) worst-case query | O(n) tree; O(log n + k) query stack and results |

Here n is the number of elements, requested movies, or licensing records,
p is the number of modeled subscription providers, and k is the number of
matching intervals. The DP stores a sparse set of reachable coverage states;
the number is at most 2ⁿ and at most 2ᵖ. Its stored platform lists are copied
when a state improves. The application accepts up to 20 movies.

Hashing is the only featured general-purpose exact-key searching technique.
Interval Tree solves the distinct range-query problem. SQLite handles
partial-title filtering. Selecting the minimum end date from the active
matches is an ordinary aggregation, not a separately implemented heap.

## Five main Python files

| File | Responsibility |
|---|---|
| `algorithms.py` | The four core techniques in one commented source file |
| `tmdb_engine.py` | Movie API, cache, bulk/global discovery and optimizer input preparation |
| `database.py` | SQLite initialization, sample dataset, watchlist and licensing operations |
| `benchmark.py` | Independent time and peak-memory measurements |
| `app.py` | Web routes, validation and server startup |

`templates/` and `static/` contain the existing frontend (HTML, CSS, JavaScript).
`tests/test_lite.py` contains a single consolidated offline automated test suite.

## Algorithm Analysis

Open Algorithm Analysis and click **Run Benchmarks**.

- Merge Sort: 100, 500, 1,000, and 2,000 integers.
- Hashing: same sizes, 100 exact-key lookups (50 hits and 50 misses);
  the index construction is measured separately.
- Dynamic Programming: 4, 8, 12, 16, and 20 movies, 10 synthetic platforms.
  Displays cost, coverage and reachable states.
- Interval Tree: 100, 500, 1,000, and 2,000 intervals, 100 date queries;
  tree construction is measured separately.

The page uses the median of five timed runs and a separate peak-memory run
using Python's tracemalloc. Values are measured on the current machine,
not hardcoded. Inputs are synthetic and seeded. Network latency is excluded.
Peak memory is traced Python allocations, not total process memory (KiB).
There is no need to compare unrelated operations against each other.

## Test

```cmd
python -m unittest discover -s tests -v
```

Tests use a temporary database and mocked TMDB responses. They check algorithms,
pages, valid and invalid API inputs, optimization, licensing, watchlist and
benchmarks without an actual token or internet connection.

## Data and limitations

- Live movie metadata and regional providers are retrieved from the TMDB API;
  provider availability is powered by JustWatch through TMDB.
- Subscription prices are illustrative INR monthly prices for Netflix,
  Amazon Prime Video and JioHotstar. Other providers are excluded from optimization
  if no modeled price is configured.
- Licensing dates are simulated academic sample records, not real OTT contracts.
- The project is a discovery/optimization prototype, not a video player.
- SQLite is local to the extracted project. A fresh database starts with an empty
  watchlist. No login/account separation is implemented.
- Without a valid private API token and internet connectivity, live search
  and availability cannot work. Licensing and benchmarks can still run.
- This Lite source is not linked to or deployed over the original GitHub/Render
  version. If deploying this project separately, use `pip install -r requirements.txt`
  and `gunicorn --bind 0.0.0.0:$PORT --timeout 120 app:app` on a Linux host.
  Set TMDB_ACCESS_TOKEN as a server environment variable.

## Viva explanation

StreamFinder Lite provides a simpler application of four DAA techniques.
Merge Sort organizes results, hashing speeds up exact lookups, Dynamic
Programming with bitmasking selects the most economical covered movie set,
and an Interval Tree identifies active licensing windows. Each technique has a
specific distinct task; the analysis page measures their scaling independently.
