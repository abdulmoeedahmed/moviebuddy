"""In-memory index of movie titles for instant autocomplete (sorting + binary search).

The index stores (normalised title, slug, title) tuples merge-sorted by the
normalised title. A prefix query is two binary searches that bound the block
of matching titles:

    build           O(n log n)   - done once, then reused until the catalogue changes
    prefix search   O(log n + k) - k = number of results returned

Searching *inside* titles (not just prefixes) also matches every word start,
so "part" finds "Dune: Part Two". Each word gets its own index entry.
"""

import re
from dataclasses import dataclass

from app.algorithms.searching import prefix_range
from app.algorithms.sorting import merge_sort


def normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip()


@dataclass(frozen=True)
class TitleMatch:
    slug: str
    title: str


class MovieTitleIndex:
    def __init__(self, movies: list[tuple[str, str]]):
        """movies: (slug, title) pairs."""
        entries: list[tuple[str, int, str, str]] = []
        for slug, title in movies:
            words = normalise(title).split()
            for position in range(len(words)):
                # "dune part two", "part two", "two" -> each word start is searchable;
                # `position` ranks full-title matches above mid-title ones.
                entries.append((" ".join(words[position:]), position, slug, title))
        self._entries = merge_sort(entries, key=lambda e: e[0])
        self._keys = [e[0] for e in self._entries]
        self._size = len(movies)

    def __len__(self) -> int:
        return self._size

    def search(self, query: str, limit: int = 8) -> list[TitleMatch]:
        q = normalise(query)
        if not q:
            return []
        lo, hi = prefix_range(self._keys, q)
        # Rank: titles that START with the query first, then alphabetical.
        hits = merge_sort(self._entries[lo:hi], key=lambda e: (e[1], e[3].lower()))
        seen: set[str] = set()
        out: list[TitleMatch] = []
        for _, _, slug, title in hits:
            if slug not in seen:
                seen.add(slug)
                out.append(TitleMatch(slug, title))
                if len(out) == limit:
                    break
        return out
