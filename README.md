# StreamFinder Lite

### OTT Regional Licensing, Geo-Blocking and Subscription Optimization Engine

StreamFinder Lite is a web-based application designed to discover movies, compare regional streaming availability, analyze licensing periods and optimize subscription costs using efficient data structures and algorithms.

Developed as an academic project for **Design and Analysis of Algorithms (DAA)**.

## Key Features

- Movie discovery and streaming availability
- Bulk movie search
- Global streaming availability comparison
- Minimum-cost subscription optimization
- Licensing period analysis
- Personalized local movie watchlist
- Algorithm performance analysis

## Algorithms and Complexity Analysis

| Algorithm | Application | Time Complexity |
|---|---|---|
| Merge Sort | Sorting and ranking records | O(n log n) |
| Hashing | Exact-key lookup and caching | O(1) average lookup |
| Dynamic Programming with Bitmasking | Subscription optimization | O(pn + p² × 2ⁿ) upper bound |
| Interval Tree | Licensing overlap queries | O(n log n) construction; O(n) worst-case query |

Here, n represents the input size or number of requested movies, and p represents the number of subscription platforms.

## Technologies Used

- Python
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- TMDB API
- Requests
- Python Tracemalloc

## Project Structure

| File | Description |
|---|---|
| algorithms.py | Core algorithm implementations |
| app.py | Flask application and API routes |
| benchmark.py | Algorithm performance evaluation |
| database.py | Database and licensing management |
| tmdb_engine.py | Movie API integration |
| templates/ | HTML templates |
| static/ | CSS, JavaScript and assets |
| tests/ | Automated test suite |
| requirements.txt | Project dependencies |

## Getting Started

### Prerequisites

- Python 3.12 recommended
- Visual Studio Code
- Python extension for VS Code
- TMDB API Read Access Token

### Running the Application in VS Code

1. Download or clone this repository.
2. Open the project folder in Visual Studio Code.
3. Open the integrated terminal.
4. Create a Python virtual environment and install the dependencies:

```bash
python -m venv .venv
```

Select the newly created virtual environment using **Python: Select Interpreter** in the VS Code Command Palette.

```bash
python -m pip install -r requirements.txt
```

5. Create a file named `.env` using `.env.example` as a reference.
6. Configure your TMDB API Read Access Token:

```env
TMDB_ACCESS_TOKEN=YOUR_TMDB_READ_ACCESS_TOKEN
```

7. Open `app.py` and click **Run Python File**.
8. Access the application at:

http://127.0.0.1:5001

The SQLite database and sample licensing records are initialized automatically.

## Algorithm Performance Evaluation

The Algorithm Analysis dashboard evaluates:

- Execution time
- Peak traced Python memory allocations
- Input size scalability
- Subscription coverage
- Reachable optimization states
- Interval query results

Execution time is calculated using the median of five runs. Memory consumption is measured separately using Python's `tracemalloc` module.

Synthetic datasets with a fixed random seed ensure reproducible benchmarking without external API latency.

To execute the benchmarks independently, open `benchmark.py` in VS Code and click **Run Python File**.

## Testing

Run the automated test suite using the VS Code integrated terminal:

```bash
python -m unittest discover -s tests -v
```

## Data Sources and Limitations

- Movie metadata and streaming availability are retrieved from TMDB.
- Streaming provider information is powered by JustWatch through TMDB.
- Licensing dates are simulated for academic demonstration.
- Subscription prices are illustrative.
- Subscription optimization currently supports selected Indian streaming platforms.
- The application supports up to 20 requested movies per optimization.
- Live movie discovery requires internet connectivity and a valid TMDB access token.
- The application does not bypass geographical restrictions or provide video playback.

## Author

**Harini Sri K B**

M.Tech – Computer Science and Engineering

Presidency University, Bengaluru

**Academic Project | Design and Analysis of Algorithms**
