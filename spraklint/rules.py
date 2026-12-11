"""Declarative rule loading, filtering, and prompt formatting."""
from __future__ import annotations

import functools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence, Tuple

DATA_DIR = Path(__file__).with_name("data")


@dataclass(frozen=True)
class Rule:
    """One declarative linting rule (by the book or by the data)."""

    name: str
    book: Optional[str]  # "sr", "tt", "consistency", "lexicon", or None (data-driven)
    pattern: Optional[str]
    ignorecase: bool
    multiline: bool
    replace: Any  # None, str template, or dict op spec
    why: str
    example: str
    source: str
    fault: bool = False
    tags: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ConsistencyRule:
    """A document-level variant pair that must be used consistently."""

    name: str
    variants: Tuple[Tuple[str, Tuple[str, ...]], ...]  # ((label, (tok1, ...)), ...)
    why: str
    example: str
    source: str
    fault: bool = True
    tags: Tuple[str, ...] = ()

    def as_rule(self) -> Rule:
        return Rule(
            name=self.name,
            book="consistency",
            pattern=None,
            ignorecase=True,
            multiline=False,
            replace=None,
            why=self.why,
            example=self.example,
            source=self.source,
            fault=self.fault,
            tags=self.tags,
        )


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=4)
def load_rules(data_dir: Path = DATA_DIR) -> Tuple[Rule, ...]:
    """Load all built-in declarative pattern rules (sr, tt, data)."""
    out = []
    for filename in ("sv_tt.json", "sv_sr.json", "sv_data.json"):
        path = data_dir / filename
        if not path.exists():
            continue
        for row in _read_json(path):
            out.append(
                Rule(
                    name=row["name"],
                    book=row.get("book"),
                    pattern=row["pattern"],
                    ignorecase=bool(row.get("ignorecase", True)),
                    multiline=bool(row.get("multiline", False)),
                    replace=row.get("replace"),
                    why=row["why"],
                    example=row["example"],
                    source=row["source"],
                    fault=bool(row.get("fault", False)),
                    tags=tuple(row.get("tags", ())),
                )
            )
    return tuple(out)


@functools.lru_cache(maxsize=4)
def load_consistency(data_dir: Path = DATA_DIR) -> Tuple[ConsistencyRule, ...]:
    """Load built-in document consistency rules."""
    path = data_dir / "consistency.json"
    if not path.exists():
        return ()
    out = []
    for row in _read_json(path):
        variants = tuple(
            (v["label"], tuple(t.lower() for t in v["tokens"]))
            for v in row["variants"]
        )
        out.append(
            ConsistencyRule(
                name=row["name"],
                variants=variants,
                why=row["why"],
                example=row["example"],
                source=row["source"],
                fault=bool(row.get("fault", True)),
                tags=tuple(row.get("tags", ())),
            )
        )
    return tuple(out)


@functools.lru_cache(maxsize=4)
def load_tags(data_dir: Path = DATA_DIR) -> dict:
    path = data_dir / "tags.json"
    return _read_json(path) if path.exists() else {}


@functools.lru_cache(maxsize=4)
def load_fitted(data_dir: Path = DATA_DIR) -> dict:
    path = data_dir / "fitted.json"
    return _read_json(path) if path.exists() else {}


def _matches_selector(rule: Rule, selectors: Sequence[str]) -> bool:
    if not selectors:
        return False
    prefixes = tuple(selectors)
    if rule.name.startswith(prefixes):
        return True
    if rule.book and rule.book in selectors:
        return True
    return not set(selectors).isdisjoint(rule.tags)


def filter_rules(
    rules: Iterable[Rule],
    books: Optional[Sequence[str]] = None,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
) -> Tuple[Rule, ...]:
    """Filter rules by active style books, name prefixes, or tags.

    When `books` is given (e.g. ("sr",)), by-the-book fault rules are restricted
    to those books unless `only` explicitly selects another prefix/book.
    Data-driven rules (`book is None`) stay enabled unless excluded by `only`/`skip`.
    """
    book_set = set(books) if books is not None else None
    out = []
    for r in rules:
        if only and not _matches_selector(r, only):
            continue
        if skip and _matches_selector(r, skip):
            continue
        if book_set is not None and r.book is not None:
            # Allow explicit `only` to override `books` (e.g. only=["sv.tt"])
            if r.book not in book_set and not (only and _matches_selector(r, only)):
                continue
        out.append(r)
    return tuple(out)
