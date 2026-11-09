"""Searching algorithms on sorted sequences.

lower_bound    - first index whose key >= target            O(log n)
upper_bound    - first index whose key >  target            O(log n)
binary_search  - index of an exact match, or -1             O(log n)
prefix_range   - [lo, hi) of keys starting with a prefix    O(log n)

All binary searches require `seq` to be sorted by the same `key`.
"""

from collections.abc import Callable, Sequence
from typing import Any, TypeVar

T = TypeVar("T")


def _identity(x: Any) -> Any:
    return x


def lower_bound(seq: Sequence[T], target: Any, key: Callable[[T], Any] = _identity) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if key(seq[mid]) < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def upper_bound(seq: Sequence[T], target: Any, key: Callable[[T], Any] = _identity) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if key(seq[mid]) <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def binary_search(seq: Sequence[T], target: Any, key: Callable[[T], Any] = _identity) -> int:
    i = lower_bound(seq, target, key)
    return i if i < len(seq) and key(seq[i]) == target else -1


def prefix_range(sorted_keys: Sequence[str], prefix: str) -> tuple[int, int]:
    """All strings starting with `prefix` form one contiguous block in a sorted list.

    lo = first key >= prefix
    hi = first key >= prefix + '\\uffff'  (the largest possible continuation)
    """
    lo = lower_bound(sorted_keys, prefix)
    hi = lower_bound(sorted_keys, prefix + "￿")
    return lo, hi
