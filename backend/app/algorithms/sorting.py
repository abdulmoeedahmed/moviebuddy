"""Sorting algorithms.

merge_sort      - O(n log n) time in every case, O(n) extra space, STABLE.
insertion_sort  - O(n^2) worst case, O(n) when the input is already (nearly) sorted,
                  O(1) extra space, stable. Used for tiny lists where its low
                  overhead wins; merge_sort hands small slices to it.

Stability matters in MovieBuddy: when two shows start at the same minute or two
movies have the same rating, their previous order (e.g. by title) is preserved,
so multi-key ordering can be done by sorting on the secondary key first.
"""

from collections.abc import Callable, Sequence
from typing import Any, TypeVar

T = TypeVar("T")

_INSERTION_CUTOFF = 16  # below this size insertion sort is faster in practice


def _identity(x: Any) -> Any:
    return x


def insertion_sort(items: Sequence[T], key: Callable[[T], Any] = _identity, reverse: bool = False) -> list[T]:
    """Return a new sorted list. Stable."""
    out = list(items)
    for i in range(1, len(out)):
        current = out[i]
        k = key(current)
        j = i - 1
        # shift larger (or smaller, if reverse) elements one place right
        while j >= 0 and (key(out[j]) < k if reverse else key(out[j]) > k):
            out[j + 1] = out[j]
            j -= 1
        out[j + 1] = current
    return out


def merge_sort(items: Sequence[T], key: Callable[[T], Any] = _identity, reverse: bool = False) -> list[T]:
    """Return a new sorted list. Stable, O(n log n).

    Keys are computed once per element (decorate-sort-undecorate), so an
    expensive key function costs O(n), not O(n log n).
    """
    decorated = [(key(item), index, item) for index, item in enumerate(items)]
    sorted_decorated = _merge_sort(decorated, reverse)
    return [item for _, _, item in sorted_decorated]


def _merge_sort(arr: list[tuple], reverse: bool) -> list[tuple]:
    n = len(arr)
    if n <= _INSERTION_CUTOFF:
        return insertion_sort(arr, key=lambda t: t[0], reverse=reverse)
    mid = n // 2
    return _merge(_merge_sort(arr[:mid], reverse), _merge_sort(arr[mid:], reverse), reverse)


def _merge(left: list[tuple], right: list[tuple], reverse: bool) -> list[tuple]:
    """Merge two sorted runs. Ties take from `left` first -> stability."""
    out: list[tuple] = []
    i = j = 0
    while i < len(left) and j < len(right):
        take_right = left[i][0] < right[j][0] if reverse else right[j][0] < left[i][0]
        if take_right:
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out
