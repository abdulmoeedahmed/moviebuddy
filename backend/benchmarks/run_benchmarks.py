"""Benchmarks for the CEP report: naive baseline vs MovieBuddy's data structures.

For each core operation it measures the naive approach and the one MovieBuddy
uses, at growing input sizes, and plots the measured times against the
theoretical complexity (a curve of the right shape fitted to the measurements).

    cd backend
    .\\.venv\\Scripts\\python.exe -m pip install -r benchmarks/requirements.txt
    .\\.venv\\Scripts\\python.exe benchmarks/run_benchmarks.py

Writes benchmarks/results/*.csv, benchmarks/results/*.png and results.md.
Times are the median of several runs, in microseconds per operation.
"""

from __future__ import annotations

import csv
import math
import random
import statistics
import string
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from app.algorithms.sorting import insertion_sort, merge_sort  # noqa: E402
from app.domain.schedule import Interval, IntervalSchedule  # noqa: E402
from app.domain.seat_matrix import SeatCell, SeatMatrix  # noqa: E402
from app.domain.title_index import MovieTitleIndex, normalise  # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
random.seed(2026)


def timed(fn, repeat: int = 7, inner: int = 1) -> float:
    """Median time of fn() in microseconds."""
    samples = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        for _ in range(inner):
            fn()
        samples.append((time.perf_counter() - t0) / inner * 1e6)
    return statistics.median(samples)


def fit(ns, ys, shape):
    """Least-squares constant c so that c * shape(n) matches the measurements."""
    xs = [shape(n) for n in ns]
    c = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
    return [c * x for x in xs]


def save(name, header, rows):
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def plot(name, title, xlabel, ns, series, log=True):
    """series: list of (label, measured, theory_label, theory_values)."""
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
    colours = ["#d1495b", "#2e86ab", "#3c9d5d", "#8e6c8a"]
    for i, (label, ys, tlabel, ty) in enumerate(series):
        col = colours[i % len(colours)]
        ax.plot(ns, ys, "o-", color=col, label=f"{label} (measured)", linewidth=1.8, markersize=4)
        if ty is not None:
            ax.plot(ns, ty, "--", color=col, alpha=0.6, label=f"{tlabel} (theory, fitted)")
    if log:
        ax.set_xscale("log")
        ax.set_yscale("log")
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("time per operation (µs)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def word(k=None):
    return "".join(random.choices(string.ascii_lowercase, k=k or random.randint(3, 9)))


# ------------------------------------------------------------ 1. title search --
def bench_search():
    """Autocomplete: linear scan over every title vs sorted word-start index + binary search."""
    sizes = [100, 300, 1_000, 3_000, 10_000, 30_000, 100_000]
    rows, base, ours = [], [], []
    for n in sizes:
        movies = [(f"m{i}", " ".join(word() for _ in range(random.randint(1, 4)))) for i in range(n)]
        index = MovieTitleIndex(movies)
        normalised = [(slug, title, normalise(title).split()) for slug, title in movies]
        queries = [normalise(random.choice(movies)[1]).split()[0][:3] for _ in range(20)]

        def naive():
            for q in queries:
                hits = [(s, t) for s, t, words in normalised if any(w.startswith(q) for w in words)]
                hits.sort(key=lambda h: h[1].lower())
                hits[:8]

        def indexed():
            for q in queries:
                index.search(q, limit=8)

        b = timed(naive, repeat=5) / len(queries)
        o = timed(indexed, repeat=9) / len(queries)
        base.append(b)
        ours.append(o)
        rows.append([n, round(b, 2), round(o, 2), round(b / o, 1)])
        print(f"search n={n:>7}: scan {b:10.1f} µs   index {o:8.1f} µs   x{b / o:,.0f}")
    save("search", ["titles", "linear_scan_us", "title_index_us", "speedup"], rows)
    plot("search", "Title search: linear scan vs sorted index (binary search)", "number of titles (n)", sizes, [
        ("Linear scan (baseline)", base, "O(n)", fit(sizes, base, lambda n: n)),
        ("MovieTitleIndex", ours, "O(log n + k log k)", fit(sizes, ours, lambda n: math.log2(n) + 8 * 3)),
    ])
    return rows


# --------------------------------------------------------- 2. clash detection --
def bench_overlap():
    """Does a new show/booking overlap anything? linear scan vs sorted intervals + max-end array."""
    sizes = [100, 300, 1_000, 3_000, 10_000, 30_000, 100_000]
    base0 = datetime(2026, 11, 20, tzinfo=timezone.utc)
    rows, base, ours = [], [], []
    for n in sizes:
        intervals = []
        t = base0
        for i in range(n):
            length = timedelta(minutes=random.randint(90, 180))
            intervals.append(Interval(t, t + length, ref=i))
            t = t + length + timedelta(minutes=random.randint(15, 60))
        schedule = IntervalSchedule(intervals)
        span = (t - base0).total_seconds()
        probes = []
        for _ in range(50):
            s = base0 + timedelta(seconds=random.uniform(0, span))
            probes.append((s, s + timedelta(minutes=120)))

        def naive():
            for s, e in probes:
                next((iv for iv in intervals if iv.overlaps(s, e)), None)

        def ours_fn():
            for s, e in probes:
                schedule.find_conflict(s, e)

        b = timed(naive, repeat=5) / len(probes)
        o = timed(ours_fn, repeat=9) / len(probes)
        base.append(b)
        ours.append(o)
        rows.append([n, round(b, 2), round(o, 2), round(b / o, 1)])
        print(f"overlap n={n:>7}: scan {b:10.1f} µs   schedule {o:8.2f} µs   x{b / o:,.0f}")
    save("overlap", ["existing_shows", "linear_scan_us", "interval_schedule_us", "speedup"], rows)
    plot("overlap", "Clash detection: linear scan vs IntervalSchedule", "shows already scheduled (n)", sizes, [
        ("Linear scan (baseline)", base, "O(n)", fit(sizes, base, lambda n: n)),
        ("IntervalSchedule.find_conflict", ours, "O(log n)", fit(sizes, ours, lambda n: math.log2(n))),
    ])
    return rows


# ---------------------------------------------------------- 3. seat conflicts --
def make_hall(rows_n, cols_n):
    seats, sid = [], 1
    for r in range(rows_n):
        label = string.ascii_uppercase[r % 26] * (1 + r // 26)
        for c in range(1, cols_n + 1):
            seats.append(SeatCell(sid, label, c, "standard"))
            sid += 1
    return seats


def bench_seat_conflict():
    """Are any of the k requested seats already taken? list scan vs hash set in SeatMatrix."""
    sizes = [100, 300, 1_000, 3_000, 10_000, 30_000]   # seats already taken in the show
    rows, base, ours = [], [], []
    for t in sizes:
        side = int(math.sqrt(t * 2)) + 1
        seats = make_hall(side, side)
        taken = random.sample([s.id for s in seats], t)
        matrix = SeatMatrix(seats, taken)
        taken_list = list(taken)
        requests = [random.sample([s.id for s in seats], 4) for _ in range(50)]

        def naive():
            for req in requests:
                [sid for sid in req if sid in taken_list]   # list membership: O(t) each

        def ours_fn():
            for req in requests:
                matrix.conflicts(req)

        b = timed(naive, repeat=5) / len(requests)
        o = timed(ours_fn, repeat=9) / len(requests)
        base.append(b)
        ours.append(o)
        rows.append([t, round(b, 2), round(o, 2), round(b / o, 1)])
        print(f"seats taken={t:>6}: list {b:10.1f} µs   matrix {o:8.2f} µs   x{b / o:,.0f}")
    save("seat_conflict", ["seats_taken", "list_scan_us", "seat_matrix_us", "speedup"], rows)
    plot("seat_conflict", "Seat conflict check (4 seats): list scan vs SeatMatrix (hash set)", "seats already taken (t)", sizes, [
        ("List scan (baseline)", base, "O(k·t)", fit(sizes, base, lambda n: n)),
        ("SeatMatrix.conflicts", ours, "O(k)", [statistics.mean(ours)] * len(sizes)),
    ])
    return rows


# --------------------------------------------------------------- 4. best seats --
def bench_best_seats():
    """Best block of 6 seats: re-check every window from scratch vs one sliding-window pass."""
    sides = [10, 20, 40, 80, 160]
    count = 6
    rows, base, ours, ns = [], [], [], []
    for side in sides:
        seats = make_hall(side, side)
        taken = random.sample([s.id for s in seats], len(seats) // 3)
        matrix = SeatMatrix(seats, taken)
        grid = [[matrix.cell(r, c) for c in range(matrix.col_count)] for r in range(matrix.row_count)]
        taken_set = set(taken)
        ideal = (matrix.row_count - 1) * matrix.IDEAL_ROW_FRACTION
        centre = (matrix.col_count - 1) / 2

        def naive():
            best = []
            for r, row in enumerate(grid):
                for start in range(0, len(row) - count + 1):
                    window = row[start:start + count]
                    if all(s is not None and s.id not in taken_set and s.category.auto_assignable(False) for s in window):
                        score = abs(r - ideal) * matrix.ROW_WEIGHT + abs(start + (count - 1) / 2 - centre)
                        best.append((score, start, r))
            best.sort()
            return best[:3]

        def ours_fn():
            matrix.best_blocks(count)

        b = timed(naive, repeat=5)
        o = timed(ours_fn, repeat=5)
        ns.append(side * side)
        base.append(b)
        ours.append(o)
        rows.append([side * side, round(b, 1), round(o, 1), round(b / o, 2)])
        print(f"best seats hall={side * side:>6}: brute {b:10.1f} µs   sliding {o:10.1f} µs   x{b / o:.1f}")
    save("best_seats", ["seats_in_hall", "brute_force_us", "sliding_window_us", "speedup"], rows)
    plot("best_seats", "Best seats (block of 6): brute-force windows vs sliding window", "seats in the hall (R·C)", ns, [
        ("Brute force (baseline)", base, "O(R·C·k)", fit(ns, base, lambda n: n * count)),
        ("SeatMatrix.best_blocks", ours, "O(R·C + m log m)", fit(ns, ours, lambda n: n)),
    ])
    return rows


# ------------------------------------------------------------------ 5. sorting --
def bench_sorting():
    """Insertion sort vs merge sort (both ours) vs Python's built-in Timsort for reference."""
    sizes = [100, 300, 1_000, 3_000, 10_000]
    rows, ins, mer, builtin = [], [], [], []
    for n in sizes:
        data = [random.random() for _ in range(n)]
        i_t = timed(lambda: insertion_sort(data), repeat=3) if n <= 3_000 else float("nan")
        m_t = timed(lambda: merge_sort(data), repeat=5)
        b_t = timed(lambda: sorted(data), repeat=7)
        ins.append(i_t)
        mer.append(m_t)
        builtin.append(b_t)
        rows.append([n, round(i_t, 1) if not math.isnan(i_t) else "", round(m_t, 1), round(b_t, 1)])
        print(f"sort n={n:>6}: insertion {i_t:12.1f} µs   merge {m_t:10.1f} µs   builtin {b_t:8.1f} µs")
    save("sorting", ["n", "insertion_sort_us", "merge_sort_us", "python_sorted_us"], rows)
    ins_n = [n for n, v in zip(sizes, ins) if not math.isnan(v)]
    ins_v = [v for v in ins if not math.isnan(v)]
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
    ax.plot(ins_n, ins_v, "o-", color="#d1495b", label="Insertion sort (measured)")
    ax.plot(ins_n, fit(ins_n, ins_v, lambda n: n * n), "--", color="#d1495b", alpha=0.6, label="O(n²) (theory, fitted)")
    ax.plot(sizes, mer, "o-", color="#2e86ab", label="Merge sort, ours (measured)")
    ax.plot(sizes, fit(sizes, mer, lambda n: n * math.log2(n)), "--", color="#2e86ab", alpha=0.6, label="O(n log n) (theory, fitted)")
    ax.plot(sizes, builtin, "o-", color="#3c9d5d", label="Python sorted() (reference)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Sorting: insertion sort vs merge sort", fontsize=11)
    ax.set_xlabel("items (n)")
    ax.set_ylabel("time per sort (µs)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "sorting.png")
    plt.close(fig)
    return rows


def table(title, header, rows):
    lines = [f"### {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(f"Python {sys.version.split()[0]} on {sys.platform}\n")
    md = [
        "# Benchmark results",
        "",
        f"Generated by `benchmarks/run_benchmarks.py` on {datetime.now():%d %b %Y %H:%M} "
        f"(Python {sys.version.split()[0]}). Times in microseconds per operation, median of several runs.",
        "",
    ]
    md.append(table("1. Title search (autocomplete)", ["titles", "linear scan (µs)", "MovieTitleIndex (µs)", "speed-up"], bench_search()))
    md.append(table("2. Clash detection", ["shows scheduled", "linear scan (µs)", "IntervalSchedule (µs)", "speed-up"], bench_overlap()))
    md.append(table("3. Seat conflict check (4 seats)", ["seats taken", "list scan (µs)", "SeatMatrix (µs)", "speed-up"], bench_seat_conflict()))
    md.append(table("4. Best block of 6 seats", ["seats in hall", "brute force (µs)", "sliding window (µs)", "speed-up"], bench_best_seats()))
    md.append(table("5. Sorting", ["n", "insertion sort (µs)", "merge sort (µs)", "Python sorted (µs)"], bench_sorting()))
    (OUT / "results.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nWrote {OUT}")
