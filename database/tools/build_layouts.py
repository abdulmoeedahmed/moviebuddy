"""Generate migrations/007_hall_layouts.sql: a seat layout for every screen.

Each screen is described as rows of seat blocks separated by aisles, e.g.
[4, 15, 4] = 4 seats, aisle, 15 seats, aisle, 4 seats. Shorter rows are
centred. Seats are numbered left to right (A1, A2, ...) and every seat gets a
grid column (`col`) so the seat map can draw aisles and centred rows.

Capacities follow published figures where they exist:
  Nueplex DHA        Cinema 1 ~270, 2 ~360, 3 ~275, 4 ~148, Royal ~48 recliners
  Nueplex Askari IV  9 screens, 1,600+ seats; two ~265, the largest ~370;
                     Nueplex now lists 11 screens (10 and 11 are smaller)
  Cinepax Ocean Mall Gold 1 & Gold 2: 49 seats, Platinum: 36 (Cinepax listings)
Row/aisle arrangements are our own approximations of each room.

    python database/tools/build_layouts.py
"""

from pathlib import Path
from string import ascii_uppercase

OUT = Path(__file__).resolve().parents[1] / "migrations" / "007_hall_layouts.sql"


def rows(spec):
    """[('A-B', [3, 12, 3]), ('C-M', [4, 13, 4])] -> [('A', [3,12,3]), ('B', ...), ...]"""
    out = []
    for labels, blocks in spec:
        first, _, last = labels.partition("-")
        last = last or first
        for i in range(ascii_uppercase.index(first), ascii_uppercase.index(last) + 1):
            out.append((ascii_uppercase[i], blocks))
    return out


# (cinema, hall, hall_type, premium_back_rows, rows)
HALLS = [
    # ------------------------------------------------------------ Nueplex DHA
    ("Nueplex Cinemas DHA", "Screen 1", "standard", 3, rows([("A-B", [3, 12, 3]), ("C-M", [4, 13, 4])])),
    ("Nueplex Cinemas DHA", "Screen 2", "standard", 3, rows([("A-B", [4, 14, 4]), ("C-O", [4, 16, 4])])),
    ("Nueplex Cinemas DHA", "Screen 3", "standard", 3, rows([("A-B", [3, 12, 3]), ("C-M", [4, 14, 4])])),
    ("Nueplex Cinemas DHA", "Screen 4", "standard", 2, rows([("A", [6, 6]), ("B-J", [7, 7]), ("K", [5, 5])])),
    ("Nueplex Cinemas DHA", "Royal Cinema", "vip", 0, rows([("A-D", [2, 2, 2, 2, 2, 2])])),
    # ------------------------------------------------------ Nueplex Askari IV
    ("Nueplex Cinemas Askari IV", "Screen 1", "standard", 3, rows([("A-B", [4, 16, 4]), ("C-P", [4, 15, 4])])),
    ("Nueplex Cinemas Askari IV", "Screen 2", "standard", 3, rows([("A-B", [3, 12, 3]), ("C-M", [4, 13, 4])])),
    ("Nueplex Cinemas Askari IV", "Screen 3", "standard", 3, rows([("A-B", [3, 12, 3]), ("C-M", [4, 13, 4])])),
    ("Nueplex Cinemas Askari IV", "Screen 4", "standard", 2, rows([("A", [2, 10, 2]), ("B-L", [3, 10, 3])])),
    ("Nueplex Cinemas Askari IV", "Screen 5", "standard", 2, rows([("A", [2, 9, 2]), ("B-K", [3, 10, 3]), ("L", [3, 3])])),
    ("Nueplex Cinemas Askari IV", "Screen 6", "standard", 2, rows([("A", [2, 10, 2]), ("B-J", [3, 10, 3])])),
    ("Nueplex Cinemas Askari IV", "Screen 7", "standard", 2, rows([("A-J", [7, 8])])),
    ("Nueplex Cinemas Askari IV", "Screen 8", "standard", 2, rows([("A-J", [7, 7])])),
    ("Nueplex Cinemas Askari IV", "Screen 9", "standard", 2, rows([("A-J", [6, 7])])),
    ("Nueplex Cinemas Askari IV", "Screen 10", "standard", 2, rows([("A-H", [6, 6]), ("I", [2, 2])])),
    ("Nueplex Cinemas Askari IV", "Screen 11", "standard", 2, rows([("A-I", [5, 5])])),
    # ----------------------------------------------------- Cinepax Ocean Mall
    ("Cinepax Ocean Mall", "The CMAXX", "standard", 3, rows([("A-B", [3, 12, 3]), ("C-K", [4, 12, 4])])),
    ("Cinepax Ocean Mall", "The Gold 1", "vip", 0, rows([("A-G", [3, 4])])),
    ("Cinepax Ocean Mall", "The Gold 2", "vip", 0, rows([("A-G", [3, 4])])),
    ("Cinepax Ocean Mall", "The Platinum", "vip", 0, rows([("A-F", [2, 2, 2])])),
]


def layout(hall_type, premium_back_rows, hall_rows):
    """Yield (row_label, seat_number, col, seat_type) for one screen."""
    width = max(sum(b) + len(b) - 1 for _, b in hall_rows)
    last_premium = len(hall_rows) - premium_back_rows
    for r, (label, blocks) in enumerate(hall_rows):
        row_width = sum(blocks) + len(blocks) - 1
        col = 1 + (width - row_width) // 2
        number = 0
        seats_in_row = sum(blocks)
        for b, size in enumerate(blocks):
            for _ in range(size):
                number += 1
                if hall_type == "vip":
                    kind = "recliner"
                elif r == 0 and number in (1, seats_in_row):
                    kind = "wheelchair"        # front row, both ends: step-free spaces
                elif r >= last_premium:
                    kind = "premium"
                else:
                    kind = "standard"
                yield label, number, col, kind
                col += 1
            col += 1  # aisle


def main():
    values, summary = [], []
    for cinema, hall, hall_type, premium, hall_rows in HALLS:
        seats = list(layout(hall_type, premium, hall_rows))
        summary.append(f"--   {cinema:<27} {hall:<13} {len(seats):>4} seats, {len(hall_rows):>2} rows")
        for row, number, col, kind in seats:
            values.append(f"  ('{cinema}', '{hall}', '{row}', {number}, {col}, '{kind}')")
    halls = ",\n".join(f"  ('{c}', '{h}', '{t}')" for c, h, t, _, _ in HALLS)

    sql = f"""-- =============================================================================
-- Migration 007: a real-world seat layout for every screen (generated by
-- database/tools/build_layouts.py - edit that file, not this one).
--
-- Adds seats.col (grid column) so the seat map can show aisles and centred
-- rows. Seat numbers stay continuous (A1, A2, ...). Seats that no longer exist
-- in a layout are deleted, or retired (inactive, col NULL) if they were ever
-- booked, so booking history is kept.
--
{chr(10).join(summary)}
--
--   psql -U postgres -d moviebuddy -f migrations/007_hall_layouts.sql
-- =============================================================================

BEGIN;

ALTER TABLE seats ADD COLUMN IF NOT EXISTS col SMALLINT CHECK (col BETWEEN 1 AND 100);
UPDATE seats SET col = seat_number WHERE col IS NULL AND is_active;

-- Names as the cinemas use them; Nueplex DHA's fifth hall is the Royal Cinema,
-- and Cinepax Ocean Mall runs two Gold screens.
UPDATE halls h SET name = 'Royal Cinema', hall_type = 'vip'
FROM cinemas c
WHERE c.id = h.cinema_id AND c.name = 'Nueplex Cinemas DHA' AND h.name = 'Screen 5';
UPDATE halls h SET name = 'The Gold 1'
FROM cinemas c
WHERE c.id = h.cinema_id AND c.name = 'Cinepax Ocean Mall' AND h.name = 'The Gold';

INSERT INTO halls (cinema_id, name, hall_type)
SELECT c.id, v.hall, v.hall_type
FROM (VALUES
{halls}
) AS v(cinema, hall, hall_type)
JOIN cinemas c ON c.name = v.cinema
ON CONFLICT (cinema_id, name) DO UPDATE SET hall_type = EXCLUDED.hall_type;

CREATE TEMP TABLE hall_layout (cinema TEXT, hall TEXT, row_label TEXT, seat_number INT, col INT, seat_type TEXT)
  ON COMMIT DROP;
INSERT INTO hall_layout VALUES
{",\n".join(values)};

CREATE TEMP TABLE layout_seats ON COMMIT DROP AS
SELECT h.id AS hall_id, l.row_label, l.seat_number, l.col, l.seat_type
FROM hall_layout l
JOIN cinemas c ON c.name = l.cinema
JOIN halls   h ON h.cinema_id = c.id AND h.name = l.hall;

-- 1. seats that stay: new position and type
UPDATE seats s
SET col = l.col, seat_type = l.seat_type, is_active = TRUE
FROM layout_seats l
WHERE s.hall_id = l.hall_id AND s.row_label = l.row_label AND s.seat_number = l.seat_number;

-- 2. seats the layout no longer has: delete, or retire if ever booked
DELETE FROM seats s
WHERE s.hall_id IN (SELECT DISTINCT hall_id FROM layout_seats)
  AND NOT EXISTS (SELECT 1 FROM layout_seats l
                  WHERE l.hall_id = s.hall_id AND l.row_label = s.row_label AND l.seat_number = s.seat_number)
  AND NOT EXISTS (SELECT 1 FROM booking_seats bs WHERE bs.seat_id = s.id);

UPDATE seats s
SET is_active = FALSE, col = NULL
WHERE s.hall_id IN (SELECT DISTINCT hall_id FROM layout_seats)
  AND NOT EXISTS (SELECT 1 FROM layout_seats l
                  WHERE l.hall_id = s.hall_id AND l.row_label = s.row_label AND l.seat_number = s.seat_number);

-- 3. new seats
INSERT INTO seats (hall_id, row_label, seat_number, seat_type, col)
SELECT l.hall_id, l.row_label, l.seat_number, l.seat_type, l.col
FROM layout_seats l
WHERE NOT EXISTS (SELECT 1 FROM seats s
                  WHERE s.hall_id = l.hall_id AND s.row_label = l.row_label AND s.seat_number = l.seat_number);

-- Royal Cinema is a recliner hall: upcoming unbooked shows move to the VIP price.
UPDATE shows s SET base_price = 1800
FROM halls h JOIN cinemas c ON c.id = h.cinema_id
WHERE s.hall_id = h.id AND c.name = 'Nueplex Cinemas DHA' AND h.name = 'Royal Cinema'
  AND s.starts_at > now() AND s.base_price < 1800
  AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.show_id = s.id);

SELECT c.name AS cinema, h.name AS hall, count(*) FILTER (WHERE s.is_active) AS seats
FROM halls h JOIN cinemas c ON c.id = h.cinema_id LEFT JOIN seats s ON s.hall_id = h.id
GROUP BY c.name, h.name ORDER BY c.name, h.name;

COMMIT;
"""
    OUT.write_text(sql, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}")
    print("\n".join(line[4:] for line in summary))


if __name__ == "__main__":
    main()
