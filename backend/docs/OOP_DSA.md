# MovieBuddy – OOP & DSA design

This document maps each required concept to the code that implements it and
the feature that uses it. Every class and algorithm below runs in the live
application (not just in examples) and is covered by tests:

- `tests/test_algorithms.py` – unit tests for every algorithm and domain class
  (including a randomised comparison against a brute-force answer)
- `tests/test_dsa_endpoints.py` – API tests for the features built on them

## Where the code lives

```
app/
  algorithms/
    sorting.py          merge sort, insertion sort
    searching.py        lower/upper bound, binary search, prefix range
  domain/               pure Python business objects (no HTTP, no SQL)
    seat_categories.py  SeatCategory class hierarchy  (inheritance, polymorphism)
    seat_matrix.py      SeatMatrix 2D grid            (encapsulation, 2D array, search)
    schedule.py         IntervalSchedule + subclasses (conflict detection)
    title_index.py      MovieTitleIndex               (sorting + binary search)
  services/             load rows from PostgreSQL -> build domain objects -> ask them
```

Services stay thin: they fetch data, build a domain object, and call its
methods. The domain layer holds the rules and can be unit-tested without a database.

---

## 1. Classes and objects

| Class | File | Responsibility |
|---|---|---|
| `SeatCell` | `domain/seat_matrix.py` | One physical seat (immutable value object) |
| `SeatMatrix` | `domain/seat_matrix.py` | The seat map of one show; answers "free?", "conflicts?", "best seats?" |
| `SeatBlock` | `domain/seat_matrix.py` | A suggested run of side-by-side seats with its score |
| `SeatCategory` + 4 subclasses | `domain/seat_categories.py` | Pricing and auto-assignment rules per seat type |
| `Interval` | `domain/schedule.py` | A half-open time slot `[start, end)` |
| `IntervalSchedule`, `HallSchedule`, `CustomerTimeline` | `domain/schedule.py` | Sorted timelines that detect overlaps |
| `MovieTitleIndex`, `TitleMatch` | `domain/title_index.py` | Sorted title index for autocomplete |

The existing layers are also object-oriented: SQLAlchemy models (`app/models/*`),
Pydantic schemas (`app/schemas/*`), and the error hierarchy in `app/core/exceptions.py`.

## 2. Encapsulation

`SeatMatrix` keeps its state private and exposes it only through methods:

| Private state | Public access |
|---|---|
| `_grid` (the 2D array) | `cell(r, c)`, `rows()` – read-only views |
| `_taken` (set of held seat ids) | `status(id)`, `conflicts(ids)`, `hold(ids)` |
| `_position` (seat id → (row, col)) | `position_of(id)`, `seat(id)`, `in` operator |
| `_row_labels`, `_cols` | `row_labels`, `row_count`, `col_count` – read-only properties |

The invariants it protects:
- A seat can only be held if it exists, is in service and is free.
- `hold()` is all-or-nothing: if any seat is invalid, nothing changes.
- Taken ids that belong to another hall are ignored when the matrix is built.

`IntervalSchedule` likewise keeps `_items` sorted and `_max_end` consistent; the
only way to add an interval is `add()`, which refuses overlaps and keeps both
lists in order.

`SeatCell`, `Interval`, `SeatBlock` and `TitleMatch` are frozen dataclasses, so
once created they cannot be modified.

## 3. Inheritance

```
SeatCategory (abstract)          IntervalSchedule
 ├── StandardSeat                 ├── HallSchedule
 ├── PremiumSeat                  └── CustomerTimeline
 ├── ReclinerSeat
 └── WheelchairSeat               AppError (core/exceptions.py)
                                   ├── NotFoundError      404
                                   ├── ConflictError      409
                                   ├── AuthenticationError 401
                                   ├── PermissionDeniedError 403
                                   └── BusinessRuleError  422
```

- `SeatCategory` is an abstract base class (`ABC`) with an abstract `multiplier()`.
  It cannot be instantiated; each subclass must provide its own multiplier.
- `HallSchedule` and `CustomerTimeline` inherit the whole conflict-detection
  algorithm and only add a time zone and their own message.
- One exception handler serves the whole `AppError` hierarchy, using each
  subclass's `status_code` and `code`.

## 4. Polymorphism

The same call does different things depending on the object's class:

| Call | Where it's used | Behaviour by class |
|---|---|---|
| `seat.category.price(base)` | seat map prices (`services/show_service.py`, `_map_seat`); booking prices (`services/booking_service.py`, `create_booking`) | Premium ×1.25; others ×1.00 |
| `seat.category.auto_assignable(accessible)` | best-seat search (`SeatMatrix._eligible`) | `WheelchairSeat` returns `False` unless the customer asks for wheelchair spaces; all others `True` |
| `schedule.conflict_message(clash)` | show scheduling (`_check_hall_free`) and booking (`create_booking`) | Hall: "This hall already has 'Dune: Part Two' on Mon 09 Nov from 18:00 to 20:18…"; Customer: "You already have tickets for 'Dune: Part Two' at 17:00…" |

`category_for(code)` is a registry (a small factory) that maps the
database value (`'premium'`) to the right object. No `if seat_type == ...`
chain exists anywhere. Adding a new seat kind means adding one subclass.

---

## 5. Sorting algorithms – `app/algorithms/sorting.py`

### Merge sort
- **Time:** O(n log n) in the best, average and worst case.
- **Space:** O(n) extra.
- **Stable:** equal keys keep their original order.
- **Implementation:** keys are computed once per element (decorate–sort–undecorate),
  and slices of 16 or fewer elements go to insertion sort, which is faster at that size.

### Insertion sort
- **Time:** O(n²) worst case, O(n) when the input is already nearly sorted.
- **Space:** O(1) extra. Stable.
- **Use:** only as the small-slice base case inside merge sort.

### Where sorting runs in the app

| Use | Code | n | Why stability / sorting matters |
|---|---|---|---|
| Order hall rows A…Z, AA… | `SeatMatrix.__init__` | rows (≤ 26) | Builds the matrix's row index |
| Rank best-seat candidates | `SeatMatrix.best_blocks` | candidate blocks | Best score first; ties stay front-to-back, left-to-right |
| Order a timeline by start time | `IntervalSchedule.__init__` | shows in a hall / a customer's tickets | Required before binary search can work |
| Build the title index | `MovieTitleIndex.__init__` | words in all titles | Required for prefix binary search |
| Rank autocomplete hits | `MovieTitleIndex.search` | matches | Title-start matches first, then A–Z |
| Order conflicting seats in errors | `SeatMatrix.conflicts` | requested seats | Messages read "A3, A4", not "A4, A3" |

## 6. Searching algorithms – `app/algorithms/searching.py`

| Function | Time | Purpose |
|---|---|---|
| `lower_bound` | O(log n) | First position whose key ≥ target |
| `upper_bound` | O(log n) | First position whose key > target |
| `binary_search` | O(log n) | Exact match or −1 |
| `prefix_range` | O(log n) | Range `[lo, hi)` of sorted strings starting with a prefix (two `lower_bound`s) |

All four require the list to be sorted by the same key. That is why the
sorting step above always comes first.

### Where searching runs in the app

**a) Title autocomplete.** Used by `GET /api/v1/movies/suggest?q=wi` and the
"Jump to:" links under the home-page search box.
- `MovieTitleIndex` stores every word-start of every title ("dune part two",
  "part two", "two"), merge-sorted.
- A query is `prefix_range` (two binary searches) plus ranking the k hits:
  **O(log n + k log k)**.
- The index is built once in **O(n log n)** and cached
  (`movie_service._get_title_index`). It is rebuilt only when the catalogue's
  fingerprint (movie count and latest update time) changes, so ordinary
  requests never pay for sorting.

**b) Conflict detection** (section 8) uses `lower_bound` on a sorted timeline.

**c) Best seats** (section 7) is a sliding-window search over the 2D matrix.

**d) Lookups by id** use hash maps (`_position`, `_taken`): **O(1)** average.

## 7. 2D seat matrix – `app/domain/seat_matrix.py`

```
          col 0   col 1   col 2  ...  col C-1        grid[r][c] = SeatCell or None (gap)
row 0 A   A1      A2      A3          A18
row 1 B   B1      B2      None        B18            ← a missing seat is a gap
...
```

| Operation | Time | Notes |
|---|---|---|
| Build | O(R·C + S log S) | S = seats; also fills the id → (r, c) hash map |
| `cell(r, c)`, `position_of(id)`, `status(id)` | O(1) | Direct index or hash lookup |
| `conflicts(ids)`, `unknown(ids)`, `out_of_service(ids)` | O(k) | k = seats requested |
| `best_blocks(count)` | O(R·C + m log m) | Sliding window over every row, then merge-sort the m candidates |

**Best-seat algorithm.**
1. For each row, keep `run` = the number of consecutive eligible seats ending
   at the current column. A seat is eligible if it exists, is in service, is
   free, is auto-assignable for its category, and matches the requested type.
2. When `run ≥ count`, the window ending here is a candidate. Its score is:
   - its distance from the ideal row (60% of the way back) × 1.5,
   - plus its distance from the row's centre.
3. Each cell is visited once, so this step is **O(R·C)**.
4. Candidates are merge-sorted by score, and up to 3 non-overlapping options are returned.

**Used in the app:**
- `GET /api/v1/shows/{id}/seats` builds the matrix and renders it row by row.
- `GET /api/v1/shows/{id}/seats/best?count=4` returns the best options. On the
  seat-selection page, the **"Pick best seats"** button calls it, and pressing
  it again moves to the next option.
- `POST /api/v1/bookings` validates the requested seats against the matrix
  (section 8).

## 8. Booking conflict detection

MovieBuddy checks three kinds of conflict. Each one has a fast check in the
application, which produces a clear message, and a guarantee in the database,
which holds even when two requests arrive at the same instant.

| Conflict | App check | Time | DB guarantee |
|---|---|---|---|
| **Seat already taken** for this show | `SeatMatrix.conflicts(ids)`: set intersection of the requested seats and the held seats | O(k) | Partial unique index on `booking_seats(show_id, seat_id)` where `released_at IS NULL` |
| **Hall double-booked:** two shows overlap in one hall | `HallSchedule.find_conflict(start, end)` | O(log n + k) | `EXCLUDE USING gist` on `(hall_id, tstzrange)` |
| **Customer double-booked:** the same person holds tickets for two shows at the same time | `CustomerTimeline.find_conflict(start, end, ignore=this_show)` | O(log n + k) | Application rule |

**Interval conflict algorithm** (`IntervalSchedule.find_conflict`):
1. Intervals are kept sorted by start time, built with merge sort in O(n log n).
   A parallel array `_max_end[i]` holds the latest end time among intervals `0..i`.
2. `i = lower_bound(starts, new_end) − 1` (binary search) finds the last
   interval that starts before the new one ends. Nothing after `i` can overlap.
3. If `_max_end[i] ≤ new_start`, nothing overlaps. That takes **O(log n)**.
4. Otherwise, walk back from `i` while `_max_end` is still greater than
   `new_start` to name the clashing interval. That takes **O(log n + k)**,
   where k is the number of intervals stepped over.

The running maximum handles a long interval that starts early and overlaps
past several later, shorter ones. `test_matches_brute_force` checks the
result against an O(n) scan on 300 random queries.

**Used in the app:**

| Path | Code | What happens |
|---|---|---|
| `POST /shows`, `PATCH /shows/{id}` | `show_service._check_hall_free` | Builds a `HallSchedule` from the hall's shows within a day of the requested slot; on a clash, returns 409 with the hall message. On reschedule it ignores the show being moved. |
| `POST /bookings` | `booking_service.create_booking` | 1. `matrix.unknown` → 422 seat not in this hall<br>2. `matrix.out_of_service` → 422<br>3. `matrix.conflicts` → 409 "Already taken: B1"<br>4. `CustomerTimeline.find_conflict` → 409 "You already have tickets for…" |

A cancelled or refunded booking drops off the customer's timeline, so the
time slot becomes free again (tested).

---

## Complexity summary

| Algorithm / operation | Time | Space | Used by |
|---|---|---|---|
| Merge sort | O(n log n) | O(n) | Matrix rows, timelines, title index, rankings |
| Insertion sort (base case) | O(n²) worst, O(n) nearly sorted | O(1) | Small slices inside merge sort |
| Binary search / lower bound | O(log n) | O(1) | Timeline conflicts, title prefix search |
| Prefix range | O(log n) | O(1) | Autocomplete |
| Title index build (cached) | O(n log n) once | O(n) | `/movies/suggest` |
| Title query | O(log n + k log k) | O(k) | `/movies/suggest` |
| Seat matrix build | O(R·C + S log S) | O(R·C) | Seat map, best seats, booking |
| Seat lookup / status | O(1) | – | Seat map, booking |
| Seat conflict check | O(k) | O(k) | `POST /bookings` |
| Best-seat sliding window | O(R·C + m log m) | O(m) | `/shows/{id}/seats/best` |
| Interval conflict check | O(log n + k) | – | Show scheduling, customer bookings |
| Interval insert | O(n) | O(n) | `IntervalSchedule.add` |
