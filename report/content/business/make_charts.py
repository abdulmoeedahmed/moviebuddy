"""Graphs for the MovieBuddy business case. Run: python make_charts.py (needs matplotlib).
Every number is listed at the top so it can be changed in one place."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path(__file__).parent
ORANGE, BLUE, GREEN = "#e5541c", "#2f6db5", "#2a9d6f"
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})

# ---- Our own data (MovieBuddy database, line-up 20-26 Nov 2026) ----
SCREENS_NOW = 22               # halls at Nueplex, Cinepax Ocean Mall, Raiha CineGold
SEATS_PER_WEEK = 65_797        # seats on sale in one week (454 shows)
AVG_TICKET = 1_095             # Rs, average ticket price in the line-up
# ---- Assumptions (estimates, change freely) ----
FEE = 30                       # Rs MovieBuddy service fee per ticket
OCCUPANCY = 0.25               # share of seats normally sold (US average ~25% in 2023)
EXTRA_OCC = 0.03               # extra seats filled thanks to online booking (+3 points)
PKR_PER_USD = 280
SAVED_TRIP = 400               # Rs a customer saves by not travelling to the counter
COST_NOW = 8_500               # Rs a month: Render Starter $7 + Neon Launch $19 + domain
seats_month_per_screen = SEATS_PER_WEEK / SCREENS_NOW * 52 / 12
stages = [  # name, screens, share of tickets booked through MovieBuddy, monthly running cost (Rs)
    ("Year 1\nKarachi, 4 cinemas", 22, 0.10, COST_NOW),
    ("Year 2\nKarachi, all cinemas", 50, 0.15, 30_000),
    ("Year 3\nAll Pakistan", 150, 0.20, 100_000),
]


def tickets(stage):
    return stage[1] * seats_month_per_screen * OCCUPANCY * stage[2]


for s in stages:
    print(f"{s[0].replace(chr(10), ' - ')}: {tickets(s):,.0f} tickets/month, "
          f"busiest-hour load {tickets(s) * 20 / (30 * 86400) * 20:.1f} requests/s")


def finish(fig, ax, name, title, note):
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK, pad=14)
    fig.text(0.01, 0.01, note, fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


def rs(v):
    return f"Rs {v / 1e6:.1f}M" if v >= 1e6 else f"Rs {v / 1e3:,.0f}k"


def hbar(name, title, note, items, colors, fmt, pad):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    items, colors = items[::-1], colors[::-1]
    ax.barh([i[0] for i in items], [i[1] for i in items], color=colors, height=0.55)
    for y, (_, v) in enumerate(items):
        ax.text(v + pad, y, fmt(v), va="center", color=INK)
    ax.set_xlim(0, max(i[1] for i in items) * 1.3)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for t in ax.get_yticklabels():
        t.set_color(INK)
    finish(fig, ax, name, title, note)


# 1. Internet users in Pakistan by year
fig, ax = plt.subplots(figsize=(9, 4.6))
yrs = ["2021", "2022", "2023", "2024", "2025"]
users_m = [61.3, 82.9, 87.4, 111.0, 116.0]
ax.bar(yrs, users_m, color=ORANGE, width=0.55)
for i, v in enumerate(users_m):
    ax.text(i, v + 2, f"{v:g}M", ha="center", color=INK, fontsize=10)
ax.tick_params(axis="x", length=0)
ax.set_ylabel("Internet users (millions, January)")
ax.grid(axis="y", color=GRID)
ax.set_axisbelow(True)
finish(fig, ax, "chart1_internet_users.png", "Internet users in Pakistan nearly doubled in 4 years",
       "Source: DataReportal, Digital 2021-2025: Pakistan (figures for January of each year).")

# 2. How fast going digital is growing
hbar("chart2_digital_growth.png", "Paying by phone is growing fast in Pakistan",
     "Sources: SBP Annual Payment Systems Review FY26; SBP quarterly report (Mar 2025); Easypaisa 2025 results; DataReportal.",
     [("Internet users, 2021 to 2025", 89), ("Digital payments, FY25 to FY26", 65),
      ("Mobile banking users, one year to Mar 2025", 33), ("Easypaisa monthly users, 2024 to 2025", 24)],
     [ORANGE] * 4, lambda v: f"+{v:g}%", 1.2)

# 3. Digital share of retail payments
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.barh(["Cash, cheque, counter", "Digital (app, wallet, card)"], [8, 92], color=[BLUE, ORANGE], height=0.55)
for y, v in enumerate([8, 92]):
    ax.text(v + 1, y, f"{v}%", va="center", color=INK)
ax.set_xlim(0, 110); ax.xaxis.set_visible(False); ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", length=0)
for tl in ax.get_yticklabels():
    tl.set_color(INK)
finish(fig, ax, "chart3_digital_payments.png", "92 of every 100 retail payments in Pakistan are now digital",
       "Source: State Bank of Pakistan, Annual Payment Systems Review FY2025-26 (share of formal retail payments by number, up from 88% in FY25).")

# 4. Online movie ticketing worldwide (projection)
fig, ax = plt.subplots(figsize=(9, 4.6))
years = list(range(2023, 2034))
size = [21.4 * 1.079 ** (y - 2023) for y in years]
ax.plot(years, size, color=ORANGE, lw=2, marker="o", ms=6)
for y, v in [(2023, size[0]), (2033, size[-1])]:
    ax.annotate(f"${v:.1f} billion", (y, v), xytext=(0, 10), textcoords="offset points", ha="center", color=INK)
ax.set_ylim(0, 55); ax.set_ylabel("Market size (US$ billion)")
ax.grid(axis="y", color=GRID)
finish(fig, ax, "chart4_online_ticketing_market.png", "Online movie ticketing worldwide is set to double by 2033",
       "Source: Market.us, Online Movie Ticketing Services Market (US$21.4B in 2023, 7.9% a year). 2024-2033 are forecasts.")

# 5. Room to grow: screens in Pakistan
hbar("chart5_room_to_grow.png", "Pakistan has far fewer cinema screens than it needs",
     "Sources: Dawn, June 2025 (110 screens); Express Tribune (about 500 screens needed; nearly 2,500 cinemas at the peak).",
     [("Cinemas at the peak (1970s-80s)", 2500), ("Screens experts say are needed", 500),
      ("Screens today (2025)", 110), ("Screens MovieBuddy already lists", 22)],
     [BLUE, BLUE, ORANGE, ORANGE], lambda v: f"{v:,}", 30)

# 6. Capacity: needed vs one server
need = [tickets(s) * 20 / (30 * 86400) * 20 for s in stages]  # 20 requests per booking, busiest hour 20x average
labels = [s[0] for s in stages] + ["What one small\nserver handled"]
vals = need + [205]
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.bar(labels, vals, color=[ORANGE] * 3 + [BLUE], width=0.55)
for i, v in enumerate(vals):
    ax.text(i, v + 3, f"{v:.0f} requests/s" if v >= 10 else f"{v:.1f} requests/s",
            ha="center", color=INK, fontsize=10)
ax.tick_params(axis="x", length=0)
ax.grid(axis="y", color=GRID)
ax.set_axisbelow(True)
ax.set_ylabel("Requests per second at the busiest hour")
finish(fig, ax, "chart6_capacity.png", "One small server already covers all of Pakistan",
       "Our load test: 205 requests/s with 0% errors. Need: 20 requests per booking, busiest hour 20x the average (estimate).")

# 7. Load test
users = [1, 5, 10, 20, 40]
med = [8, 22, 44, 90, 237]
p95 = [15, 40, 121, 406, 968]
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.plot(users, med, color=ORANGE, lw=2, marker="o", ms=7, label="Typical response (median)")
ax.plot(users, p95, color=BLUE, lw=2, marker="o", ms=7, label="Slowest 5% (p95)")
ax.axhline(1000, color=MUTED, lw=1, ls="--")
ax.text(1, 1020, "1 second", color=MUTED, fontsize=9)
ax.set_xlabel("Users on the site at the same moment")
ax.set_ylabel("Response time (ms)")
ax.set_xticks(users)
ax.grid(axis="y", color=GRID)
ax.legend(frameon=False, loc="upper left")
finish(fig, ax, "chart7_load_test.png", "Still under 1 second with 40 people at once",
       "MovieBuddy load test, 15 s per level, 0% errors at every level (backend/benchmarks/load_test.py).")
print("done")

# 8. Karachi: cinemas closing
fig, ax = plt.subplots(figsize=(9, 4.6))
rows = [("Capri Cinema", "closed 2023"), ("Atrium Cinemas, Saddar", "closed 2024"),
        ("Universe Cineplex, Seaview", "closed"), ("Bambino Cinema", "closed"),
        ("Mega Multiplex", "closed")][::-1]
for y, (name, when) in enumerate(rows):
    ax.barh(y, 1, color=ORANGE, height=0.6)
    ax.text(0.02, y, name, va="center", color="white", fontsize=11, fontweight="bold")
    ax.text(1.03, y, when, va="center", color=INK, fontsize=10.5)
ax.set_xlim(0, 1.5); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.axis("off")
finish(fig, ax, "chart8_karachi_cinemas_closing.png", "Karachi cinemas that have shut down",
       "Sources: Express Tribune, 18 Mar 2025 and 6 Oct 2024; PakistaniCinema.Net, 17 Mar 2025.")

# 9. Karachi: fewer people coming to the cinema
fig, ax = plt.subplots(figsize=(9, 4.6))
names = ["Nueplex", "Cinepax"]
before, after = [100, 100], [50, 77.5]
w = 0.34
ax.bar([i - w / 2 - 0.01 for i in range(2)], before, w, color=BLUE, label="2018")
ax.bar([i + w / 2 + 0.01 for i in range(2)], after, w, color=ORANGE, label="2019")
for i in range(2):
    ax.text(i - w / 2, 102, "100", ha="center", color=INK)
    ax.text(i + w / 2, after[i] + 2, "50 (half)" if i == 0 else "75-80", ha="center", color=INK)
ax.set_xticks(range(2), names); ax.tick_params(axis="x", length=0)
ax.set_ylim(0, 120); ax.set_ylabel("Cinema business (2018 = 100)")
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper right")
finish(fig, ax, "chart9_karachi_audience_falling.png", "Fewer people coming to Karachi's big cinemas",
       "Source: The News on Sunday (TNS), 2019: Nueplex said business halved vs 2018; Cinepax said it fell 20-25%.")
print("done 2")
