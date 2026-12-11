"""spraklint: fast single-pass Swedish text linter.

Marks what is off in a Swedish text:
- By the book (`fault=True`): declarative rules from Språkrådet (`book="sr"`, default)
  and TT-språket (`book="tt"`), with suggested replacements where unambiguous.
- By the data (`fault=False`): lexical/structural markers fitted on text piles
  (e.g. `translated` vs `native`), producing a Poisson log-likelihood `leaning`.
- Document layer (Scope 2): quote masking, variant consistency (`idag`/`i dag`, `sa`/`sade`),
  and whole-text statistics (`LIX`, `OVIX`, `MTLD`, punctuation rates, repeated openers).
- Optional lexicon layer (Scope 3): zero-ML SALDO/Kelly lookup for split compounds,
  unambiguous gender/verb errors, and OOV rate.
"""
from __future__ import annotations

import functools
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple, Union

from .engine import Engine
from .lexicon import BUNDLED_SALDO, LEXICON_RULES, Lexicon, load_lexicon
from .rules import (
    DATA_DIR,
    ConsistencyRule,
    Rule,
    filter_rules,
    load_consistency,
    load_fitted,
    load_rules,
    load_tags,
)
from .scan import WORD_RE, scan
from .score import compute_leaning, rule_rates
from .stats import Stats, check_consistency, compute_stats

DEFAULT_BOOKS: Tuple[str, ...] = ("sr",)
DEFAULT_EXTS: Tuple[str, ...] = (".txt", ".md", ".rst")

# Process-local worker state for parallel `check_iter(..., workers > 1)`.
_WORKER_LINTER: Optional["Linter"] = None


def _init_worker(config: dict) -> None:
    global _WORKER_LINTER
    _WORKER_LINTER = Linter(**config)


def _worker_check(text: str) -> "Result":
    assert _WORKER_LINTER is not None
    return _WORKER_LINTER.check(text)


@dataclass(frozen=True)
class Mark:
    """One hit of one rule in a text."""

    start: int
    end: int
    text: str
    rule: Rule
    replacement: Optional[str] = None

    @property
    def feature(self) -> Rule:
        """Backwards-compatible alias for `rule`."""
        return self.rule


@dataclass(frozen=True)
class Result:
    """Result of linting one text (lightweight: does not retain raw input text)."""

    marks: Tuple[Mark, ...]
    stats: Stats
    leaning: Dict[str, float]

    @property
    def words(self) -> int:
        return self.stats.words

    @property
    def faults(self) -> List[Mark]:
        return [m for m in self.marks if m.rule.fault]

    @property
    def score(self) -> float:
        """Faults per 1,000 words."""
        return 1000.0 * len(self.faults) / max(self.stats.words, 1)

    def to_dict(self, fitted: Optional[Mapping[str, dict]] = None) -> dict:
        fit = load_fitted() if fitted is None else fitted
        return {
            "score": round(self.score, 2),
            "words": self.stats.words,
            "stats": self.stats.to_dict(),
            "leaning": {name: round(val, 3) for name, val in self.leaning.items()},
            "marks": [
                {
                    "start": m.start,
                    "end": m.end,
                    "text": m.text,
                    "replacement": m.replacement,
                    "rule": m.rule.name,
                    "book": m.rule.book,
                    "tags": list(m.rule.tags),
                    "why": m.rule.why,
                    "source": m.rule.source,
                    "fault": m.rule.fault,
                    "leans": {
                        lname: round(math.log(t / a), 3)
                        for lname, (a, t) in rule_rates(m.rule, fit).items()
                    },
                }
                for m in self.marks
            ],
        }


def corrected(text: str, marks: Sequence[Mark]) -> str:
    """Return `text` with all non-overlapping mark replacements applied (earliest wins)."""
    out: List[str] = []
    at = 0
    for m in marks:
        if m.replacement is not None and m.start >= at:
            out.append(text[at : m.start])
            out.append(m.replacement)
            at = m.end
    out.append(text[at:])
    return "".join(out)


def report(
    text: str,
    result: Result,
    path: Optional[Union[str, Path]] = None,
    fitted: Optional[Mapping[str, dict]] = None,
    show_stats: bool = False,
) -> str:
    """Format a human-readable Unix-style report (`[path:]line:col rule verdict`)."""
    fit = load_fitted() if fitted is None else fitted
    prefix = f"{path}:" if path is not None else ""
    out: List[str] = []

    for m in result.marks:
        toward = [
            f"{lname} {math.log(t / a):+.1f}"
            for lname, (a, t) in rule_rates(m.rule, fit).items()
            if t > a
        ]
        if not (m.rule.fault or toward):
            continue
        line = text.count("\n", 0, m.start) + 1
        col = m.start - text.rfind("\n", 0, m.start)
        verdict = "fault" if m.rule.fault else ", ".join(toward)
        tags = f" ({', '.join(m.rule.tags)})" if m.rule.tags else ""
        instead = "" if m.replacement is None else f' -> "{m.replacement}"'
        out.append(f"{prefix}{line}:{col} {m.rule.name}  {verdict}{tags}")
        out.append(f'  "{m.text}"{instead}')
        out.append(f"  {m.rule.why}")

    n = len(result.faults)
    header = f"{path}: " if path is not None else ""
    if out:
        out.append("")
    out.append(
        f"{header}{n} fault{'' if n == 1 else 's'} in {result.stats.words} words, "
        f"{result.score:.0f} for each 1000"
    )
    for lname, val in result.leaning.items():
        against = fit.get(lname, {}).get("against", "other")
        out.append(f"leans {lname} {val:+.1f} (against {against}; 0 is balance)")
    if show_stats and result.stats.sentences:
        s = result.stats
        oov = f", OOV {s.oov_rate * 100:.1f}%" if s.oov_rate is not None else ""
        out.append(
            f"stats: {s.sentences} sent, LIX {s.lix:.1f}, OVIX {s.ovix:.1f}, "
            f"MTLD {s.mtld:.1f}, mean_sent {s.mean_sent_len:.1f}w{oov}"
        )
    return "\n".join(out)


def iter_files(
    paths: Sequence[Union[str, Path]],
    exts: Sequence[str] = DEFAULT_EXTS,
) -> Iterator[Path]:
    """Yield files from a list of file or directory paths (recursively, sorted, skipping dotfiles)."""
    ext_set = {e.lower() if e.startswith(".") else "." + e.lower() for e in exts}
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            yield p
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if not child.is_file():
                    continue
                if any(part.startswith(".") for part in child.relative_to(p).parts):
                    continue
                if not ext_set or child.suffix.lower() in ext_set:
                    yield child
        else:
            raise FileNotFoundError(str(p))


class Linter:
    """Reusable, pre-compiled single-pass Swedish linter."""

    def __init__(
        self,
        books: Optional[Sequence[str]] = DEFAULT_BOOKS,
        only: Sequence[str] = (),
        skip: Sequence[str] = (),
        leanings: Sequence[str] = (),
        skip_quotes: bool = True,
        consistency: bool = True,
        stats: bool = True,
        lexicon: Optional[Union[bool, str, Path, Lexicon]] = None,
        fitted: Optional[Mapping[str, dict]] = None,
        data_dir: Path = DATA_DIR,
    ):
        self._books = None if books is None else tuple(books)
        self._only = tuple(only)
        self._skip = tuple(skip)
        self._leanings = tuple(leanings)
        self.skip_quotes = bool(skip_quotes)
        self.consistency_enabled = bool(consistency)
        self.stats_enabled = bool(stats)
        self.fitted = dict(load_fitted(data_dir) if fitted is None else fitted)
        self.tags = load_tags(data_dir)
        self._data_dir = data_dir
        self._lexicon_path: Optional[str] = None

        if isinstance(lexicon, Lexicon):
            self.lexicon: Optional[Lexicon] = lexicon
        elif lexicon is True:
            self._lexicon_path = str(BUNDLED_SALDO)
            self.lexicon = load_lexicon(BUNDLED_SALDO)
        elif lexicon:
            self._lexicon_path = str(lexicon)
            self.lexicon = load_lexicon(Path(lexicon))
        else:
            self.lexicon = None

        all_rules = load_rules(data_dir)
        self.active_rules: Tuple[Rule, ...] = filter_rules(
            all_rules, books=self._books, only=self._only, skip=self._skip
        )
        self.engine = Engine(self.active_rules)

        # Filter consistency rules by only/skip (consistency is enabled unless excluded)
        if self.consistency_enabled:
            cons = load_consistency(data_dir)
            self.consistency_rules: Tuple[ConsistencyRule, ...] = tuple(
                cr
                for cr in cons
                if (
                    not self._only
                    or cr.name.startswith(self._only)
                    or "consistency" in self._only
                    or not set(self._only).isdisjoint(cr.tags)
                )
                and not (
                    self._skip
                    and (
                        cr.name.startswith(self._skip)
                        or "consistency" in self._skip
                        or not set(self._skip).isdisjoint(cr.tags)
                    )
                )
            )
        else:
            self.consistency_rules = ()

        # Filter optional lexicon rules by only/skip
        if self.lexicon is not None:
            self._lexicon_allowed = {
                r.name
                for r in filter_rules(LEXICON_RULES, books=None, only=self._only, skip=self._skip)
            }
        else:
            self._lexicon_allowed = set()

    def _worker_config(self) -> dict:
        if self.lexicon is not None and self._lexicon_path is None:
            raise ValueError("workers > 1 requires `lexicon` to be a file path, not an in-memory object.")
        return {
            "books": self._books,
            "only": self._only,
            "skip": self._skip,
            "leanings": self._leanings,
            "skip_quotes": self.skip_quotes,
            "consistency": self.consistency_enabled,
            "stats": self.stats_enabled,
            "lexicon": self._lexicon_path,
            "fitted": self.fitted,
            "data_dir": self._data_dir,
        }

    def check(self, text: str) -> Result:
        """Lint a single Swedish text in one pass."""
        scanned = scan(text, find_quotes=self.skip_quotes)
        raw_hits = self.engine.match(scanned)

        marks: List[Mark] = []
        hit_counts: Dict[str, int] = {}
        rules = self.active_rules
        skip_q = self.skip_quotes

        for start, end, r_idx, rep in raw_hits:
            rule = rules[r_idx]
            if skip_q and "skip_in_quotes" in rule.tags and scanned.in_quote(start, end):
                continue
            marks.append(Mark(start, end, text[start:end], rule, rep))
            if not rule.fault:
                hit_counts[rule.name] = hit_counts.get(rule.name, 0) + 1

        # Scope 2: consistency checks
        if self.consistency_rules:
            for start, end, rule, rep in check_consistency(
                scanned, self.consistency_rules, skip_quotes=skip_q
            ):
                marks.append(Mark(start, end, text[start:end], rule, rep))

        # Scope 3: optional zero-ML lexicon checks
        oov_rate: Optional[float] = None
        if self.lexicon is not None:
            oov_rate = self.lexicon.oov_rate(scanned)
            if self._lexicon_allowed:
                for start, end, rule, rep in self.lexicon.check(scanned):
                    if rule.name not in self._lexicon_allowed:
                        continue
                    if skip_q and "skip_in_quotes" in rule.tags and scanned.in_quote(start, end):
                        continue
                    marks.append(Mark(start, end, text[start:end], rule, rep))

        marks.sort(key=lambda m: (m.start, m.end, m.rule.name))
        st = compute_stats(scanned, compute_full=self.stats_enabled, oov_rate=oov_rate)
        leaning = compute_leaning(
            rules, hit_counts, st.words, self.fitted, leanings=self._leanings
        )
        return Result(marks=tuple(marks), stats=st, leaning=leaning)

    def check_iter(
        self,
        texts: Iterable[str],
        workers: int = 1,
        chunksize: int = 64,
    ) -> Iterator[Result]:
        """Lazily lint a stream of texts (optionally in parallel across processes)."""
        if workers <= 1:
            for t in texts:
                yield self.check(t)
            return
        cfg = self._worker_config()
        with ProcessPoolExecutor(
            max_workers=workers, initializer=_init_worker, initargs=(cfg,)
        ) as ex:
            yield from ex.map(_worker_check, texts, chunksize=chunksize)

    def check_path(
        self,
        path: Union[str, Path],
        exts: Sequence[str] = DEFAULT_EXTS,
    ) -> Iterator[Tuple[Path, Result]]:
        """Lint a file or recursively lint all matching text files in a directory."""
        for p in iter_files([path], exts=exts):
            yield p, self.check(p.read_text(encoding="utf-8"))

    def fix(self, text: str, max_passes: int = 3) -> str:
        """Check `text` and apply replacements until convergence (handles cascading fixes)."""
        cur = text
        for _ in range(max(max_passes, 1)):
            res = self.check(cur)
            nxt = corrected(cur, res.marks)
            if nxt == cur:
                break
            cur = nxt
        return cur

    def rules(self) -> str:
        """Render active rules as human- and LLM-readable text."""
        out: List[str] = []
        # Include active pattern rules + consistency rules
        all_active: List[Rule] = list(self.active_rules) + [
            cr.as_rule() for cr in self.consistency_rules
        ]
        if self.lexicon is not None:
            all_active += [r for r in LEXICON_RULES if r.name in self._lexicon_allowed]

        for r in all_active:
            out.append(f"{r.name}: {r.why}")
            out.append(f"  e.g. {r.example}")
            if r.pattern is not None:
                single = Linter(
                    books=None,
                    only=(r.name,),
                    skip_quotes=False,
                    consistency=False,
                    stats=False,
                    data_dir=self._data_dir,
                )
                mended = corrected(
                    r.example, [m for m in single.check(r.example).marks if m.rule.name == r.name]
                )
                if mended != r.example:
                    out.append(f"    -> {mended}")
            for lname, (against, toward) in rule_rates(r, self.fitted).items():
                against_name = self.fitted[lname]["against"]
                out.append(
                    f"  by the data, hits for each 1000 words: {against_name} {against:g}, {lname} {toward:g}"
                )
            out.append(("  by the book: " if r.fault else "  source: ") + r.source)
            for tag in r.tags:
                if tag in self.tags:
                    out.append(f"  tag {tag}: {self.tags[tag]}")
        return "\n".join(out)

    def explain(self) -> List[Tuple[str, str, str]]:
        """Inspect which execution path (`token`, `token-gated`, `literal-gated`, `regex`) each rule uses."""
        return self.engine.explain()


@functools.lru_cache(maxsize=16)
def _cached_linter(
    books: Optional[Tuple[str, ...]],
    only: Tuple[str, ...],
    skip: Tuple[str, ...],
    skip_quotes: bool,
    consistency: bool,
    stats: bool,
    lexicon: Optional[Union[bool, str]] = None,
) -> Linter:
    return Linter(
        books=books,
        only=only,
        skip=skip,
        skip_quotes=skip_quotes,
        consistency=consistency,
        stats=stats,
        lexicon=lexicon,
    )


def check(
    text: str,
    books: Optional[Sequence[str]] = DEFAULT_BOOKS,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
    skip_quotes: bool = True,
    consistency: bool = True,
    stats: bool = True,
    lexicon: Optional[Union[bool, str, Path]] = None,
) -> Result:
    """Convenience one-liner to lint a Swedish text (caches the compiled Linter)."""
    b = None if books is None else tuple(books)
    lex_key = str(lexicon) if isinstance(lexicon, Path) else lexicon
    return _cached_linter(b, tuple(only), tuple(skip), skip_quotes, consistency, stats, lex_key).check(text)


def fix(
    text: str,
    books: Optional[Sequence[str]] = DEFAULT_BOOKS,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
    skip_quotes: bool = True,
    consistency: bool = True,
    lexicon: Optional[Union[bool, str, Path]] = None,
) -> str:
    """Convenience one-liner: lint and apply all suggested replacements."""
    b = None if books is None else tuple(books)
    lex_key = str(lexicon) if isinstance(lexicon, Path) else lexicon
    return _cached_linter(b, tuple(only), tuple(skip), skip_quotes, consistency, False, lex_key).fix(text)


def rules(
    books: Optional[Sequence[str]] = DEFAULT_BOOKS,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
    consistency: bool = True,
) -> str:
    """Render active rules as prompt-ready text."""
    b = None if books is None else tuple(books)
    return _cached_linter(b, tuple(only), tuple(skip), False, consistency, False).rules()


def features(
    books: Optional[Sequence[str]] = None,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
) -> Tuple[Rule, ...]:
    """Return active declarative `Rule` objects (default: all books)."""
    return filter_rules(load_rules(), books=books, only=only, skip=skip)


__all__ = [
    "DEFAULT_BOOKS",
    "DEFAULT_EXTS",
    "Lexicon",
    "Linter",
    "Mark",
    "Result",
    "Rule",
    "Stats",
    "WORD_RE",
    "check",
    "corrected",
    "features",
    "fix",
    "iter_files",
    "report",
    "rules",
]
