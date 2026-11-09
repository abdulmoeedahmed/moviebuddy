"""Time-slot conflict detection (sorting + binary search + inheritance).

An IntervalSchedule keeps half-open intervals [start, end) sorted by start
time, plus a running maximum of end times. To test whether a new slot
[s, e) clashes with anything:

  1. Binary-search for i = the last interval that starts before e.
     Nothing after i can overlap, because those start at or after e.
  2. If max(end of intervals 0..i) <= s, nothing overlaps -> done.   O(log n)
  3. Otherwise walk back from i (stopping once the running max end
     drops to <= s) to name the clashing interval.                   O(log n + k)

Building the schedule merge-sorts the intervals: O(n log n).
Adding one interval: binary search for the slot, then list insert: O(n).

Two subclasses reuse the algorithm and only differ in how they explain a
conflict (polymorphism through an overridden method):

    HallSchedule      - a hall can't screen two shows at once
    CustomerTimeline  - a customer can't attend two shows at once
"""

from collections.abc import Hashable, Iterable
from dataclasses import dataclass
from datetime import datetime, tzinfo

from app.algorithms.searching import lower_bound
from app.algorithms.sorting import merge_sort


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime
    ref: Hashable          # what the interval belongs to (e.g. a show id)
    title: str = ""        # human-readable name for messages

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("An interval must end after it starts")

    def overlaps(self, start: datetime, end: datetime) -> bool:
        return self.start < end and start < self.end


class IntervalSchedule:
    def __init__(self, intervals: Iterable[Interval] = ()):
        self._items: list[Interval] = merge_sort(intervals, key=lambda iv: iv.start)
        self._rebuild_max_end()

    def _rebuild_max_end(self) -> None:
        self._max_end: list[datetime] = []
        running = None
        for iv in self._items:
            running = iv.end if running is None or iv.end > running else running
            self._max_end.append(running)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def find_conflict(self, start: datetime, end: datetime, ignore: Hashable | None = None) -> Interval | None:
        """First stored interval overlapping [start, end), skipping `ignore`; None if free."""
        i = lower_bound(self._items, end, key=lambda iv: iv.start) - 1
        while i >= 0 and self._max_end[i] > start:
            iv = self._items[i]
            if iv.ref != ignore and iv.overlaps(start, end):
                return iv
            i -= 1
        return None

    def add(self, interval: Interval) -> None:
        """Insert keeping the list sorted. Refuses overlaps."""
        clash = self.find_conflict(interval.start, interval.end)
        if clash is not None:
            raise ValueError(self.conflict_message(clash))
        i = lower_bound(self._items, interval.start, key=lambda iv: iv.start)
        self._items.insert(i, interval)
        self._rebuild_max_end()

    # -- overridden by subclasses ------------------------------------------------
    def conflict_message(self, clash: Interval) -> str:
        return f"Clashes with '{clash.title}' ({clash.start:%H:%M}-{clash.end:%H:%M})."


class HallSchedule(IntervalSchedule):
    """Screenings in one hall (end times include cleaning)."""

    def __init__(self, intervals: Iterable[Interval] = (), tz: tzinfo | None = None):
        super().__init__(intervals)
        self._tz = tz

    def conflict_message(self, clash: Interval) -> str:
        start, end = clash.start.astimezone(self._tz), clash.end.astimezone(self._tz)
        return (
            f"This hall already has '{clash.title}' on {start:%a %d %b} from "
            f"{start:%H:%M} to {end:%H:%M} (including cleaning time). Pick a time after it ends."
        )


class CustomerTimeline(IntervalSchedule):
    """Shows a customer already holds tickets for."""

    def __init__(self, intervals: Iterable[Interval] = (), tz: tzinfo | None = None):
        super().__init__(intervals)
        self._tz = tz

    def conflict_message(self, clash: Interval) -> str:
        start = clash.start.astimezone(self._tz)
        return (
            f"You already have tickets for '{clash.title}' at {start:%H:%M} on {start:%a %d %b}, "
            f"which overlaps this show."
        )
