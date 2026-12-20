"""Find MovieLens movies from titles typed by a person.

MovieLens writes titles like "Matrix, The (1999)". People type "the matrix".
Both are turned into the same simple form before they are compared.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass

YEAR = re.compile(r"\((\d{4})\)\s*$")
TRAILING_ARTICLE = re.compile(r"^(.*), (the|a|an|les|le|la|il|el|das|der|die)$")


@dataclass(frozen=True)
class Movie:
    movie_id: int
    title: str
    genres: str
    rating_count: int


def split_year(title: str) -> tuple[str, str | None]:
    """Split "Toy Story (1995)" into "Toy Story" and "1995"."""
    found = YEAR.search(title)
    if not found:
        return title.strip(), None
    return title[: found.start()].strip(), found.group(1)


def normalize(name: str) -> str:
    """Lower case, article in front, no accents or punctuation."""
    name = unicodedata.normalize("NFKD", name.lower().strip())
    name = "".join(char for char in name if not unicodedata.combining(char))
    # Drop a foreign title in brackets: "Shanghai Triad (Yao a yao ...)"
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name) or name
    moved = TRAILING_ARTICLE.match(name)
    if moved:
        name = f"{moved.group(2)} {moved.group(1)}"
    name = name.replace("&", " and ").replace("'", "")
    return " ".join(re.sub(r"[^\w]+", " ", name).split())


class TitleMatcher:
    """Look up movies by title: exact name first, then part of the name."""

    def __init__(self, movies: list[Movie]) -> None:
        self._entries = []
        for movie in movies:
            name, year = split_year(movie.title)
            self._entries.append((normalize(name), year, movie))

    def find(self, query: str) -> list[Movie]:
        """Return matching movies, the most rated one first."""
        name, year = split_year(query)
        wanted = normalize(name)
        if not wanted:
            return []
        entries = [entry for entry in self._entries if year is None or entry[1] == year]
        matches = [movie for known, _, movie in entries if known == wanted]
        if not matches:
            # Whole words only, so "Alien" does not match "Salient".
            matches = [movie for known, _, movie in entries if f" {wanted} " in f" {known} "]
        return sorted(matches, key=lambda movie: -movie.rating_count)

    def suggest(self, query: str, limit: int = 3) -> list[str]:
        """Return titles that look similar, for spelling mistakes."""
        wanted = normalize(split_year(query)[0])
        titles = {}
        for known, _, movie in self._entries:
            titles.setdefault(known, movie.title)
        return [titles[name] for name in difflib.get_close_matches(wanted, titles, n=limit, cutoff=0.7)]
