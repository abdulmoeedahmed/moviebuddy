"""Unit tests for the algorithms and domain classes (no database needed)."""

import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.algorithms.searching import binary_search, lower_bound, prefix_range, upper_bound
from app.algorithms.sorting import insertion_sort, merge_sort
from app.domain.schedule import CustomerTimeline, HallSchedule, Interval, IntervalSchedule
from app.domain.seat_categories import (
    GallerySeat,
    PremiumSeat,
    SeatCategory,
    StandardSeat,
    WheelchairSeat,
    all_categories,
    category_for,
)
from app.domain.seat_matrix import SeatCell, SeatMatrix, SeatStatus
from app.domain.title_index import MovieTitleIndex


# ------------------------------------------------------------------ sorting --
class TestSorting:
    @pytest.mark.parametrize("sort", [merge_sort, insertion_sort])
    def test_matches_builtin_sorted(self, sort):
        rng = random.Random(42)
        for n in (0, 1, 2, 15, 16, 17, 100, 1000):
            data = [rng.randint(-50, 50) for _ in range(n)]
            assert sort(data) == sorted(data)
            assert sort(data, reverse=True) == sorted(data, reverse=True)

    @pytest.mark.parametrize("sort", [merge_sort, insertion_sort])
    def test_stable(self, sort):
        shows = [("19:00", "Wicked"), ("13:00", "Dune"), ("19:00", "Moana"), ("13:00", "Alien")]
        assert sort(shows, key=lambda s: s[0]) == [
            ("13:00", "Dune"), ("13:00", "Alien"), ("19:00", "Wicked"), ("19:00", "Moana"),
        ]

    def test_multi_key_via_stability(self):
        movies = [("Inside Out 2", 7.6), ("Wicked", 7.5), ("Deadpool", 7.6), ("Dune", 8.5)]
        by_title = merge_sort(movies, key=lambda m: m[0])
        by_rating = merge_sort(by_title, key=lambda m: m[1], reverse=True)
        assert [m[0] for m in by_rating] == ["Dune", "Deadpool", "Inside Out 2", "Wicked"]

    def test_does_not_mutate_input_and_key_called_once_per_item(self):
        data = [3, 1, 2]
        calls = []
        merge_sort(data, key=lambda x: calls.append(x) or x)
        assert data == [3, 1, 2] and sorted(calls) == [1, 2, 3]


# ---------------------------------------------------------------- searching --
class TestSearching:
    data = [1, 3, 3, 3, 7, 9]

    def test_bounds(self):
        assert lower_bound(self.data, 3) == 1 and upper_bound(self.data, 3) == 4
        assert lower_bound(self.data, 0) == 0 and lower_bound(self.data, 10) == 6

    def test_binary_search(self):
        assert binary_search(self.data, 7) == 4
        assert binary_search(self.data, 3) == 1   # first occurrence
        assert binary_search(self.data, 4) == -1
        assert binary_search([], 1) == -1

    def test_with_key(self):
        shows = [{"t": 10}, {"t": 20}, {"t": 30}]
        assert binary_search(shows, 20, key=lambda s: s["t"]) == 1

    def test_prefix_range(self):
        keys = ["dune", "dune part two", "frozen iii", "moana", "moana 2"]
        assert prefix_range(keys, "dune") == (0, 2)
        assert prefix_range(keys, "moana") == (3, 5)
        assert prefix_range(keys, "x") == (5, 5)


# ----------------------------------------------------------- seat categories --
class TestSeatCategories:
    def test_inheritance(self):
        for cat in all_categories():
            assert isinstance(cat, SeatCategory)
        with pytest.raises(TypeError):
            SeatCategory()  # abstract

    def test_polymorphic_pricing(self):
        base = Decimal("1000")
        prices = {c.code: c.price(base) for c in all_categories()}
        assert prices == {"standard": 1000, "premium": 1000, "recliner": 1000, "gallery": 2000,
                          "wheelchair": 1000}
        assert GallerySeat().price(Decimal("999.50")) == Decimal("1999.00")

    def test_polymorphic_auto_assign(self):
        assert StandardSeat().auto_assignable() is True
        assert WheelchairSeat().auto_assignable() is False
        assert WheelchairSeat().auto_assignable(accessible=True) is True

    def test_registry(self):
        assert isinstance(category_for("premium"), PremiumSeat)
        with pytest.raises(ValueError):
            category_for("couch")


# ---------------------------------------------------------------- seat matrix --
def hall(rows="ABCDE", per_row=8, wheelchair=("A1", "A2"), premium_rows="E", gaps=()):
    seats, sid = [], 1
    for r in rows:
        for n in range(1, per_row + 1):
            label = f"{r}{n}"
            if label in gaps:
                continue
            kind = "wheelchair" if label in wheelchair else "premium" if r in premium_rows else "standard"
            seats.append(SeatCell(sid, r, n, kind))
            sid += 1
    return seats


def ids_of(matrix, *labels):
    by_label = {matrix.seat(sid).label: sid for r in range(matrix.row_count)
                for c in range(matrix.col_count)
                if (cell := matrix.cell(r, c)) is not None for sid in [cell.id]}
    return [by_label[label] for label in labels]


class TestSeatMatrix:
    def test_layout_is_a_2d_grid(self):
        m = SeatMatrix(hall(gaps=("C4",)))
        assert (m.row_count, m.col_count) == (5, 8)
        assert m.cell(0, 0).label == "A1" and m.cell(4, 7).label == "E8"
        assert m.cell(2, 3) is None                   # the gap
        assert m.capacity() == 39

    def test_row_ordering_handles_double_letters(self):
        seats = [SeatCell(1, "AA", 1, "standard"), SeatCell(2, "B", 1, "standard"), SeatCell(3, "A", 1, "standard")]
        assert SeatMatrix(seats).row_labels == ("A", "B", "AA")

    def test_status_and_conflicts(self):
        seats = hall()
        m = SeatMatrix(seats + [SeatCell(999, "F", 1, "standard", active=False)], taken_ids=[3, 4])
        assert m.status(3) == SeatStatus.TAKEN
        assert m.status(5) == SeatStatus.AVAILABLE
        assert m.status(999) == SeatStatus.UNAVAILABLE
        assert [s.label for s in m.conflicts([4, 5, 3])] == ["A3", "A4"]
        assert m.unknown([1, 12345]) == [12345]
        assert [s.label for s in m.out_of_service([999, 1])] == ["F1"]

    def test_hold_is_all_or_nothing(self):
        m = SeatMatrix(hall(), taken_ids=[3])
        with pytest.raises(ValueError):
            m.hold([5, 3])                # 3 is taken
        assert m.status(5) == SeatStatus.AVAILABLE  # nothing changed
        m.hold([5, 6])
        assert m.status(5) == SeatStatus.TAKEN

    def test_taken_ids_from_other_halls_are_ignored(self):
        m = SeatMatrix(hall(), taken_ids=[77777])
        assert m.available_count() == m.capacity()

    def test_best_block_prefers_centre_behind_middle(self):
        m = SeatMatrix(hall())
        best = m.best_blocks(2)[0]
        # 5 rows -> ideal row index 2.4 -> row C; centre of 8 seats -> seats 4-5
        assert best.labels == ["C4", "C5"]

    def test_best_block_avoids_taken_seats_and_gaps(self):
        seats = hall(gaps=("C6",))
        m = SeatMatrix(seats, taken_ids=[s.id for s in seats if s.label in ("C4", "C5")])
        for block in m.best_blocks(3):
            labels = block.labels
            assert not {"C4", "C5"} & set(labels)
            rows = {l[0] for l in labels}
            numbers = [int(l[1:]) for l in labels]
            assert len(rows) == 1 and numbers == list(range(numbers[0], numbers[0] + 3))  # side by side

    def test_wheelchair_spaces_only_when_requested(self):
        m = SeatMatrix(hall(rows="A", per_row=2))        # A1, A2 are wheelchair spaces
        assert m.best_blocks(1) == []
        assert m.best_blocks(1, accessible=True)[0].labels[0] in ("A1", "A2")

    def test_options_do_not_overlap_and_are_ranked(self):
        options = SeatMatrix(hall()).best_blocks(4, limit=3)
        assert len(options) == 3
        assert [o.score for o in options] == sorted(o.score for o in options)
        all_ids = [s.id for o in options for s in o.seats]
        assert len(all_ids) == len(set(all_ids))

    def test_no_room(self):
        assert SeatMatrix(hall(rows="B", per_row=3)).best_blocks(4) == []


# ------------------------------------------------------------------ schedule --
T0 = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)


def at(h, m=0):
    return T0 + timedelta(hours=h, minutes=m)



class TestSeatMatrixAisles:
    """Real layouts: seats numbered continuously, aisles and centring as empty columns."""

    @staticmethod
    def row(label, blocks, width, start_id):
        """One row of seat blocks separated by one-column aisles, centred in `width`."""
        seats, sid = [], start_id
        col = 1 + (width - (sum(blocks) + len(blocks) - 1)) // 2
        number = 0
        for size in blocks:
            for _ in range(size):
                number += 1
                seats.append(SeatCell(sid, label, number, "standard", True, col))
                sid += 1
                col += 1
            col += 1
        return seats

    def test_columns_place_seats_and_leave_aisles_empty(self):
        m = SeatMatrix(self.row("A", [2, 3, 2], 9, 1))   # cols 1-2, 4-6, 8-9
        assert m.col_count == 9
        assert m.cell(0, 2) is None and m.cell(0, 6) is None          # the two aisles
        assert m.cell(0, 3).label == "A3"                              # numbering skips no number

    def test_shorter_row_is_centred(self):
        m = SeatMatrix(self.row("A", [3], 7, 1) + self.row("B", [7], 7, 10))
        assert [s.column for s in m.rows()[0][1]] == [3, 4, 5]

    def test_best_block_never_crosses_an_aisle(self):
        # A row of [2, 3, 2]: four side-by-side seats only exist across an aisle.
        m = SeatMatrix(self.row("A", [2, 3, 2], 9, 1))
        assert m.best_blocks(4) == []
        assert [b.labels for b in m.best_blocks(3)] == [["A3", "A4", "A5"]]

    def test_seat_without_col_falls_back_to_its_number(self):
        m = SeatMatrix([SeatCell(1, "A", 1, "standard"), SeatCell(2, "A", 2, "standard")])
        assert m.position_of(2) == (0, 1)

class TestSchedule:
    def schedule(self, cls=IntervalSchedule):
        return cls([
            Interval(at(9), at(12), 3, "Wicked"),
            Interval(at(0), at(3), 1, "Dune"),       # given out of order: the schedule sorts them
            Interval(at(4), at(6), 2, "Moana"),
        ])

    def test_sorted_on_build(self):
        assert [iv.ref for iv in self.schedule()] == [1, 2, 3]

    @pytest.mark.parametrize("start, end, expected", [
        (at(3), at(4), None),          # exactly in the gap, touching both neighbours
        (at(2), at(5), 1),             # overlaps Dune (and Moana) -> latest-starting clash reported
        (at(5), at(8), 2),
        (at(6), at(9), None),
        (at(11), at(13), 3),
        (at(-2), at(0), None),         # ends when Dune starts
        (at(-1), at(20), 3),           # swallows everything
    ])
    def test_find_conflict(self, start, end, expected):
        clash = self.schedule().find_conflict(start, end)
        if expected is None:
            assert clash is None
        else:
            assert clash is not None and clash.overlaps(start, end)
            if expected != 1:
                assert clash.ref == expected

    def test_ignore_self_when_rescheduling(self):
        s = self.schedule()
        assert s.find_conflict(at(4, 30), at(6, 30), ignore=2) is None

    def test_long_earlier_interval_is_found(self):
        # A long interval that starts first must still be found behind shorter later ones.
        s = IntervalSchedule([Interval(at(0), at(10), "long"), Interval(at(1), at(2), "short")])
        assert s.find_conflict(at(5), at(6)).ref == "long"

    def test_add_keeps_order_and_refuses_overlap(self):
        s = self.schedule()
        s.add(Interval(at(6), at(9), 4, "Gap filler"))
        assert [iv.ref for iv in s] == [1, 2, 4, 3]
        with pytest.raises(ValueError):
            s.add(Interval(at(1), at(2), 5, "Clash"))

    def test_invalid_interval(self):
        with pytest.raises(ValueError):
            Interval(at(2), at(1), 1)

    def test_subclasses_explain_conflicts_differently(self):
        hall_msg = self.schedule(HallSchedule).conflict_message(Interval(at(0), at(3), 1, "Dune"))
        cust_msg = self.schedule(CustomerTimeline).conflict_message(Interval(at(0), at(3), 1, "Dune"))
        assert hall_msg.startswith("This hall already has 'Dune'")
        assert cust_msg.startswith("You already have tickets for 'Dune'")

    def test_matches_brute_force(self):
        rng = random.Random(7)
        ivs = []
        for i in range(60):
            s = rng.randint(0, 500)
            ivs.append(Interval(at(0, s), at(0, s + rng.randint(1, 90)), i))
        sched = IntervalSchedule(ivs)
        for _ in range(300):
            s = rng.randint(-50, 600)
            e = s + rng.randint(1, 60)
            brute = any(iv.overlaps(at(0, s), at(0, e)) for iv in ivs)
            assert (sched.find_conflict(at(0, s), at(0, e)) is not None) == brute


# --------------------------------------------------------------- title index --
class TestTitleIndex:
    idx = MovieTitleIndex([
        ("dune-part-two", "Dune: Part Two"), ("moana-2", "Moana 2"), ("inside-out-2", "Inside Out 2"),
        ("the-wild-robot", "The Wild Robot"), ("deadpool-wolverine", "Deadpool & Wolverine"),
    ])

    def search(self, q):
        return [m.title for m in self.idx.search(q)]

    def test_prefix(self):
        assert self.search("du") == ["Dune: Part Two"]
        assert self.search("DEAD") == ["Deadpool & Wolverine"]

    def test_word_start_inside_title(self):
        assert self.search("wild") == ["The Wild Robot"]
        assert self.search("part") == ["Dune: Part Two"]

    def test_title_start_ranked_first(self):
        idx = MovieTitleIndex([("a", "Robots of Mars"), ("b", "The Wild Robot")])
        assert [m.title for m in idx.search("robot")] == ["Robots of Mars", "The Wild Robot"]

    def test_no_match_and_empty(self):
        assert self.search("zzz") == [] and self.search("  ") == []
