"""Canonical single-pass text scanner: tokens, words, sentences, and quote spans."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

# Word definition matching spraklint's word-count spec:
# "1.000", "18:30", and "EU-länder" count as one word each.
WORD_RE = re.compile(r"\w+(?:[.,:'’-]\w+)*")

# Token definition for the single-pass rule index & consistency/lexicon checks:
# maximal runs of [\w-] align exactly with (?<![\w-]) ... (?![\w-]) rule bounds.
TOKEN_RE = re.compile(r"[\w-]+")

# Verbatim quote spans: straight double quotes, Swedish ”...”, guillemets »...» / «...».
# Restricted to reasonable lengths within a paragraph so an unclosed quote never swallows a doc.
QUOTE_RE = re.compile(
    r'"[^"\n]{1,600}"|”[^”\n]{1,600}”|»[^»«\n]{1,600}[»«]|«[^»«\n]{1,600}»'
)


@dataclass(frozen=True)
class ScanResult:
    """Result of one canonical scan over a document."""

    text: str
    tokens: Tuple[Tuple[int, int, str, str], ...]  # (start, end, raw, lowered)
    word_count: int
    quote_spans: Tuple[Tuple[int, int], ...]

    def in_quote(self, start: int, end: int) -> bool:
        """Return True if [start, end) lies inside any detected quote span."""
        spans = self.quote_spans
        if not spans:
            return False
        # Binary search by quote start
        lo, hi = 0, len(spans)
        while lo < hi:
            mid = (lo + hi) // 2
            if spans[mid][0] <= start:
                lo = mid + 1
            else:
                hi = mid
        idx = lo - 1
        return idx >= 0 and spans[idx][0] <= start and end <= spans[idx][1]


def scan(text: str, find_quotes: bool = True) -> ScanResult:
    """Scan `text` into tokens, word count, and optional verbatim quote spans."""
    tokens: List[Tuple[int, int, str, str]] = [
        (m.start(), m.end(), m.group(0), m.group(0).lower())
        for m in TOKEN_RE.finditer(text)
    ]
    word_count = len(WORD_RE.findall(text))
    quote_spans = (
        tuple((m.start(), m.end()) for m in QUOTE_RE.finditer(text))
        if find_quotes and any(ch in text for ch in '"”»«')
        else ()
    )
    return ScanResult(
        text=text,
        tokens=tuple(tokens),
        word_count=word_count,
        quote_spans=quote_spans,
    )
