"""Load test of the deployed MovieBuddy API (read-only, no accounts needed).

Simulated visitors loop through what a real visitor does on the site:
film list -> showtimes -> seat map -> best seats -> title search. Each level
of concurrency runs for a fixed time; we record throughput (requests per
second), median and 95th-percentile latency, and errors.

    cd backend
    .\\.venv\\Scripts\\python.exe benchmarks/load_test.py https://moviebuddy-q17t.onrender.com

Only GET requests are sent, so no data is created or changed. Writes
benchmarks/results/load_test.csv, load_test.png and load_test.md.
"""

from __future__ import annotations

import asyncio
import csv
import random
import statistics
import sys
import time
from pathlib import Path

import httpx
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://moviebuddy-q17t.onrender.com").rstrip("/")
API = BASE + "/api/v1"
LEVELS = [1, 5, 10, 20, 40]          # concurrent virtual users
SECONDS = 15                         # per level
OUT = Path(__file__).resolve().parent / "results"
OUT.mkdir(exist_ok=True)
QUERIES = ["go", "hu", "eb", "wi", "cl", "be", "sp", "ro"]


async def warm_up(client):
    """The free Render instance sleeps; wake it before measuring."""
    for _ in range(30):
        try:
            r = await client.get(BASE + "/health", timeout=60)
            if r.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        await asyncio.sleep(3)
    raise SystemExit("server did not wake up")


async def user(client, shows, stop_at, lat, errs):
    while time.perf_counter() < stop_at:
        show = random.choice(shows)
        for path in (
            "/movies?status=now_showing&page_size=24",
            f"/shows?movie_slug={show['movie']['slug']}&page_size=50",
            f"/shows/{show['id']}/seats",
            f"/shows/{show['id']}/seats/best?count=2",
            f"/movies/suggest?q={random.choice(QUERIES)}",
        ):
            if time.perf_counter() >= stop_at:
                return
            t0 = time.perf_counter()
            try:
                r = await client.get(API + path, timeout=30)
                ok = r.status_code == 200
            except httpx.HTTPError:
                ok = False
            ms = (time.perf_counter() - t0) * 1000
            (lat if ok else errs).append(ms)


async def main():
    limits = httpx.Limits(max_connections=200, max_keepalive_connections=200)
    async with httpx.AsyncClient(limits=limits, headers={"User-Agent": "MovieBuddy-load-test"}) as client:
        await warm_up(client)
        shows = (await client.get(API + "/shows?page_size=100", timeout=60)).json()["items"]
        rows = []
        for n in LEVELS:
            lat, errs = [], []
            start = time.perf_counter()
            stop_at = start + SECONDS
            await asyncio.gather(*(user(client, shows, stop_at, lat, errs) for _ in range(n)))
            elapsed = time.perf_counter() - start
            total = len(lat) + len(errs)
            q = statistics.quantiles(lat, n=100) if len(lat) >= 2 else [0] * 99
            row = [n, total, round(total / elapsed, 1), round(statistics.median(lat), 0),
                   round(q[94], 0), round(max(lat), 0), round(100 * len(errs) / max(total, 1), 2)]
            rows.append(row)
            print(f"{n:>3} users: {row[2]:6.1f} req/s   median {row[3]:5.0f} ms   p95 {row[4]:5.0f} ms   errors {row[6]}%")
            await asyncio.sleep(5)   # let the server settle between levels

    header = ["users", "requests", "throughput_rps", "median_ms", "p95_ms", "max_ms", "error_pct"]
    with open(OUT / "load_test.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

    fig, ax1 = plt.subplots(figsize=(7.2, 4.4), dpi=150)
    users = [r[0] for r in rows]
    ax1.plot(users, [r[4] for r in rows], "o-", color="#d1495b", label="95th-percentile latency")
    ax1.plot(users, [r[3] for r in rows], "o--", color="#d1495b", alpha=0.55, label="median latency")
    ax1.set_xlabel("concurrent users")
    ax1.set_ylabel("latency (ms)")
    ax1.grid(True, alpha=0.25)
    ax2 = ax1.twinx()
    ax2.plot(users, [r[2] for r in rows], "s-", color="#2e86ab", label="throughput")
    ax2.set_ylabel("throughput (requests / s)")
    lines = ax1.get_legend_handles_labels()
    lines2 = ax2.get_legend_handles_labels()
    ax1.legend(lines[0] + lines2[0], lines[1] + lines2[1], fontsize=8, loc="center right")
    ax1.set_title(f"Load test of the MovieBuddy API ({BASE.split('//')[1]})", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "load_test.png")

    md = ["| users | requests | throughput (req/s) | median (ms) | p95 (ms) | max (ms) | errors (%) |", "|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    (OUT / "load_test.md").write_text(
        f"Load test of {BASE} on {time.strftime('%d %b %Y %H:%M')}, {SECONDS} s per level, GET requests only.\n\n" + "\n".join(md) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
