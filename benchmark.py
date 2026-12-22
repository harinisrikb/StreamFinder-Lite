"""Measure each retained technique independently; no network calls."""
import random
import tracemalloc
from datetime import date, timedelta
from statistics import median
from time import perf_counter

from algorithms import merge_sort, hash_index, hash_lookup, dp_optimizer, IntervalTree


def measure(function, repeats=5):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        value = function()
        times.append((perf_counter() - start) * 1000)
    tracemalloc.start()
    try:
        value = function()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return value, {"time_ms": median(times), "peak_memory_kb": peak / 1024}


def run_benchmarks():
    rng = random.Random(42)
    sorting, hashing, optimizer, licensing = [], [], [], []
    base = date(2020, 1, 1)
    for size in (100, 500, 1000, 2000):
        values = rng.sample(range(size * 10), size)
        _, sort_metrics = measure(lambda: merge_sort(values))
        sorting.append({"input_size": size, **sort_metrics})

        index, setup = measure(lambda: hash_index(values))
        targets = values[:50] + [-1] * 50  # 50 known hits and 50 known misses.
        found, lookup = measure(lambda: [hash_lookup(index, t) for t in targets])
        hashing.append({"input_size": size, "queries": len(targets),
                        "hits": sum(v is not None for v in found), "setup": setup, **lookup})

        records = []
        for i in range(size):
            start = base + timedelta(days=rng.randrange(3650))
            end = start + timedelta(days=rng.randrange(30, 181))
            records.append({"id": i, "start_date": start.isoformat(), "end_date": end.isoformat()})
        tree, build = measure(lambda: IntervalTree(records))
        queries = [base + timedelta(days=rng.randrange(3830)) for _ in range(100)]
        matches, query = measure(lambda: [tree.search(d, d) for d in queries])
        licensing.append({"input_size": size, "queries": len(queries),
                          "matches": sum(map(len, matches)), "setup": build, **query})

    for size in (4, 8, 12, 16, 20):
        movies = list(range(size))
        prices = {f"Platform {p + 1}": rng.randint(99, 499) for p in range(10)}
        coverage = {p: {m for m in movies if rng.random() < .35} for p in prices}
        # Ensure the synthetic optimization problem has full coverage.
        for m in movies:
            coverage[f"Platform {m % 10 + 1}"].add(m)
        result, metrics = measure(lambda: dp_optimizer(movies, coverage, prices))
        optimizer.append({"input_size": size, "platform_count": len(prices), **metrics,
                          "total_cost": result["total_cost"], "covered_movies": result["covered_movies"],
                          "states": result["states"]})
    return {"sorting": sorting, "hashing": hashing, "optimizer": optimizer, "licensing": licensing,
            "methodology": {"repeats": 5, "random_seed": 42,
                            "dataset": "Synthetic test data", "queries": 100,
                            "memory": "Peak traced Python allocations, excluding input data"}}


if __name__ == "__main__":
    import json
    print(json.dumps(run_benchmarks(), indent=2))
