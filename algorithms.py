"""The four core algorithmic techniques used by StreamFinder Lite."""
from datetime import date


# 1. Merge Sort — stable divide-and-conquer sorting, O(n log n).
def merge_sort(items, key=lambda value: value, reverse=False):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        if (a >= b if reverse else a <= b):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    return merged + left[i:] + right[j:]


# 2. Hashing — build a dictionary once, then lookup by exact key.
# Average build O(n), lookup O(1), storage O(n).
def hash_index(items, key=lambda value: value):
    index = {}
    for item in items:
        index.setdefault(key(item), item)
    return index


def hash_lookup(index, key):
    return index.get(key)


# 3. Dynamic Programming + bitmasking — minimum-price movie coverage.
# Each mask represents which movies are covered; retain only its cheapest plan.
def dp_optimizer(movies, platform_movies, prices):
    movies = list(dict.fromkeys(movies))
    if len(movies) > 20:
        raise ValueError("A maximum of 20 movies is supported.")
    movie_bits = {movie: 1 << i for i, movie in enumerate(movies)}
    full_mask = (1 << len(movies)) - 1
    dp = {0: (0, [])}
    for platform, covered in platform_movies.items():
        if platform not in prices:
            continue
        mask = 0
        for movie in covered:
            mask |= movie_bits.get(movie, 0)
        if not mask:
            continue
        updated = dp.copy()  # Each subscription can be selected only once.
        for old_mask, (cost, selected) in dp.items():
            new_mask = old_mask | mask
            new_cost = cost + prices[platform]
            if new_mask not in updated or new_cost < updated[new_mask][0]:
                updated[new_mask] = (new_cost, selected + [platform])
        dp = updated

    # If full coverage is impossible, maximize coverage, then minimize cost.
    best = full_mask if full_mask in dp else max(
        dp, key=lambda mask: (mask.bit_count(), -dp[mask][0])
    )
    cost, selected = dp[best]
    return {
        "platforms": selected,
        "total_cost": cost,
        "covered_movies": best.bit_count(),
        "uncovered_movies": [m for m in movies if not best & movie_bits[m]],
        "states": len(dp),
    }


# 4. Interval Tree — locate overlapping licensing date ranges.
class IntervalNode:
    def __init__(self, record):
        self.record = record
        self.start = date.fromisoformat(record["start_date"])
        self.end = date.fromisoformat(record["end_date"])
        self.max_end = self.end
        self.left = self.right = None


class IntervalTree:
    def __init__(self, records):
        ordered = merge_sort(records, key=lambda r: r["start_date"])
        self.root = self._build(ordered, 0, len(ordered))

    def _build(self, records, lo, hi):
        if lo >= hi:
            return None
        mid = (lo + hi) // 2
        node = IntervalNode(records[mid])
        node.left = self._build(records, lo, mid)
        node.right = self._build(records, mid + 1, hi)
        for child in (node.left, node.right):
            if child:
                node.max_end = max(node.max_end, child.max_end)
        return node

    def search(self, query_start, query_end):
        """Return all intervals overlapping the inclusive query range."""
        results = []

        def visit(node):
            if node is None or node.max_end < query_start:
                return
            visit(node.left)
            if node.start <= query_end and node.end >= query_start:
                results.append(node.record)
            if node.start <= query_end:
                visit(node.right)

        visit(self.root)
        return results
