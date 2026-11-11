"""The seat map of one show as a 2D matrix (encapsulation + 2D arrays + search).

    grid[r][c]  ->  SeatCell | None        r = row index (A=0, B=1, ...)
                                           c = grid column - 1 (seat.col)
    None marks a gap: an aisle, or the empty space beside a shorter row.
    Seat numbers stay continuous (A1, A2, ...) while columns can skip, so a
    run of side-by-side seats never crosses an aisle.

Everything else (who is sitting where, which seats are broken) is private
state that can only be read or changed through methods, so the matrix can
never get into an inconsistent state - e.g. a seat can't be held twice and
a missing seat can't be booked.

Complexities (R rows, C columns, k = seats in a request):
    build                 O(R*C + S log S)  S = seats (row labels merge-sorted)
    cell / position_of    O(1)              direct index / hash map
    status                O(1)
    conflicts / validate  O(k)              set membership per requested seat
    hold                  O(k)
    best_blocks           O(R*C + m log m)  sliding window over every row,
                                            then merge-sort the m candidates
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from app.algorithms.sorting import merge_sort
from app.domain.seat_categories import SeatCategory, category_for


class SeatStatus(str, Enum):
    AVAILABLE = "available"
    TAKEN = "taken"
    UNAVAILABLE = "unavailable"   # seat exists but is out of service


@dataclass(frozen=True)
class SeatCell:
    """One physical seat. Immutable value object."""

    id: int
    row_label: str
    seat_number: int
    seat_type: str
    active: bool = True
    col: int | None = None   # grid column; defaults to the seat number

    @property
    def column(self) -> int:
        return self.col if self.col is not None else self.seat_number

    @property
    def label(self) -> str:
        return f"{self.row_label}{self.seat_number}"

    @property
    def category(self) -> SeatCategory:
        return category_for(self.seat_type)


def row_order_key(row_label: str) -> tuple[int, str]:
    """'A' < 'B' < ... < 'Z' < 'AA' (shorter labels first, then alphabetical)."""
    return len(row_label), row_label


@dataclass(frozen=True)
class SeatBlock:
    """A run of side-by-side seats suggested to the customer."""

    seats: tuple[SeatCell, ...]
    score: float  # lower is better

    @property
    def labels(self) -> list[str]:
        return [s.label for s in self.seats]


class SeatMatrix:
    # Customers tend to prefer seats a little behind the middle of the hall.
    IDEAL_ROW_FRACTION = 0.6
    ROW_WEIGHT = 1.5  # one row off-ideal "costs" as much as 1.5 seats off-centre

    def __init__(self, seats: Iterable[SeatCell], taken_ids: Iterable[int] = ()):
        seats = list(seats)
        row_labels = merge_sort({s.row_label for s in seats}, key=row_order_key)
        self._row_labels: tuple[str, ...] = tuple(row_labels)
        self._row_index: dict[str, int] = {label: i for i, label in enumerate(row_labels)}
        self._cols: int = max((s.column for s in seats), default=0)

        self._grid: list[list[SeatCell | None]] = [[None] * self._cols for _ in row_labels]
        self._position: dict[int, tuple[int, int]] = {}
        for s in seats:
            r, c = self._row_index[s.row_label], s.column - 1
            self._grid[r][c] = s
            self._position[s.id] = (r, c)

        # Only seats that exist in this hall can be marked taken.
        self._taken: set[int] = {sid for sid in taken_ids if sid in self._position}

    # ------------------------------------------------------------ read-only API --
    @property
    def row_count(self) -> int:
        return len(self._row_labels)

    @property
    def col_count(self) -> int:
        return self._cols

    @property
    def row_labels(self) -> tuple[str, ...]:
        return self._row_labels

    def __contains__(self, seat_id: int) -> bool:
        return seat_id in self._position

    def cell(self, r: int, c: int) -> SeatCell | None:
        return self._grid[r][c]

    def position_of(self, seat_id: int) -> tuple[int, int]:
        return self._position[seat_id]

    def seat(self, seat_id: int) -> SeatCell:
        r, c = self._position[seat_id]
        return self._grid[r][c]  # type: ignore[return-value]

    def status(self, seat_id: int) -> SeatStatus:
        seat = self.seat(seat_id)
        if not seat.active:
            return SeatStatus.UNAVAILABLE
        return SeatStatus.TAKEN if seat_id in self._taken else SeatStatus.AVAILABLE

    def capacity(self) -> int:
        return sum(1 for row in self._grid for s in row if s is not None and s.active)

    def available_count(self) -> int:
        return self.capacity() - sum(1 for sid in self._taken if self.seat(sid).active)

    def rows(self) -> list[tuple[str, list[SeatCell]]]:
        """Row by row, seats left to right, gaps skipped (for rendering the seat map)."""
        return [
            (label, [s for s in self._grid[r] if s is not None])
            for r, label in enumerate(self._row_labels)
        ]

    # ---------------------------------------------------- booking conflict checks --
    def unknown(self, seat_ids: Iterable[int]) -> list[int]:
        """Requested ids that are not seats of this hall."""
        return [sid for sid in seat_ids if sid not in self._position]

    def out_of_service(self, seat_ids: Iterable[int]) -> list[SeatCell]:
        return [self.seat(sid) for sid in seat_ids if sid in self._position and not self.seat(sid).active]

    def conflicts(self, seat_ids: Iterable[int]) -> list[SeatCell]:
        """Requested seats that someone else already holds: a set intersection, O(k)."""
        clashing = set(seat_ids) & self._taken
        return merge_sort((self.seat(sid) for sid in clashing), key=lambda s: (row_order_key(s.row_label), s.seat_number))

    def hold(self, seat_ids: Iterable[int]) -> None:
        """Mark seats as taken. All-or-nothing: raises without changing anything on a problem."""
        ids = list(seat_ids)
        if self.unknown(ids) or self.out_of_service(ids) or self.conflicts(ids) or len(set(ids)) != len(ids):
            raise ValueError("Cannot hold these seats")
        self._taken.update(ids)

    # ------------------------------------------------------ best-available search --
    def best_blocks(
        self,
        count: int,
        *,
        accessible: bool = False,
        seat_type: str | None = None,
        limit: int = 3,
    ) -> list[SeatBlock]:
        """Find runs of `count` free, side-by-side seats, best first.

        Sliding window: walk each row once keeping the length of the current
        run of eligible seats; every time the run reaches `count`, the window
        ending here is a candidate. That is O(C) per row -> O(R*C) overall.
        Candidates are then ranked with merge sort (stable, so ties keep
        front-to-back, left-to-right order).
        """
        if count < 1 or self.row_count == 0:
            return []
        ideal_row = (self.row_count - 1) * self.IDEAL_ROW_FRACTION
        centre = (self._cols - 1) / 2

        candidates: list[SeatBlock] = []
        for r, row in enumerate(self._grid):
            run = 0
            for c, seat in enumerate(row):
                if self._eligible(seat, accessible, seat_type):
                    run += 1
                else:
                    run = 0
                if run >= count:
                    start = c - count + 1
                    middle = (start + c) / 2
                    score = abs(r - ideal_row) * self.ROW_WEIGHT + abs(middle - centre)
                    candidates.append(SeatBlock(tuple(row[start : c + 1]), round(score, 3)))  # type: ignore[arg-type]

        ranked = merge_sort(candidates, key=lambda b: b.score)
        # Return distinct suggestions (don't offer two blocks that share seats).
        chosen: list[SeatBlock] = []
        used: set[int] = set()
        for block in ranked:
            ids = {s.id for s in block.seats}
            if ids & used:
                continue
            chosen.append(block)
            used |= ids
            if len(chosen) == limit:
                break
        return chosen

    def _eligible(self, seat: SeatCell | None, accessible: bool, seat_type: str | None) -> bool:
        return (
            seat is not None
            and seat.active
            and seat.id not in self._taken
            and seat.category.auto_assignable(accessible)          # polymorphic call
            and (seat_type is None or seat.seat_type == seat_type)
        )
