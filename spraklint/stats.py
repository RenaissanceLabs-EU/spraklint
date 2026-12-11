"""Scope 2: single-pass document statistics and variant consistency checks."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .replace import OPENS
from .rules import ConsistencyRule, Rule
from .scan import ScanResult

_SENT_SPLIT = re.compile(r"[.!?]+(?:\s+|$)|\n{2,}")
_PUNCT_MARKS = (",", "–", "—", ";", "!", "?", ":")
_SPACE_RE = re.compile(r"\s+\Z")


@dataclass(frozen=True)
class Stats:
    """Whole-document readability, lexical diversity, and punctuation statistics."""

    words: int
    sentences: int
    mean_word_len: float
    mean_sent_len: float
    lix: float
    ovix: float
    mtld: float
    punct_per_1k: Dict[str, float]
    repeated_openers: int
    oov_rate: Optional[float] = None

    def to_dict(self) -> dict:
        d = {
            "words": self.words,
            "sentences": self.sentences,
            "mean_word_len": round(self.mean_word_len, 2),
            "mean_sent_len": round(self.mean_sent_len, 2),
            "lix": round(self.lix, 2),
            "ovix": round(self.ovix, 2),
            "mtld": round(self.mtld, 2),
            "punct_per_1k": {k: round(v, 2) for k, v in self.punct_per_1k.items()},
            "repeated_openers": self.repeated_openers,
        }
        if self.oov_rate is not None:
            d["oov_rate"] = round(self.oov_rate, 4)
        return d


def _mtld_one_way(words: Sequence[str], threshold: float = 0.72) -> float:
    n = len(words)
    if n == 0:
        return 0.0
    factors = 0.0
    types = set()
    toks = 0
    for w in words:
        toks += 1
        types.add(w)
        if len(types) / toks <= threshold:
            factors += 1.0
            types.clear()
            toks = 0
    if toks > 0:
        ttr = len(types) / toks
        if ttr < 1.0:
            factors += (1.0 - ttr) / (1.0 - threshold)
    return n / factors if factors > 0 else float(n)


def _compute_mtld(words: Sequence[str], threshold: float = 0.72) -> float:
    if len(words) < 2:
        return float(len(words))
    fwd = _mtld_one_way(words, threshold)
    bwd = _mtld_one_way(words[::-1], threshold)
    return 0.5 * (fwd + bwd)


def _compute_ovix(n_tokens: int, n_types: int) -> float:
    if n_tokens <= 1 or n_types <= 1:
        return 0.0
    if n_types >= n_tokens:
        # Degenerate case (every token unique): ln(2 - 1) = 0 -> cap gracefully
        return float(n_tokens)
    ln_n = math.log(n_tokens)
    ln_v = math.log(n_types)
    denom = math.log(2.0 - (ln_v / ln_n))
    return ln_n / denom if denom > 0 else 0.0


def compute_stats(
    scanned: ScanResult,
    compute_full: bool = True,
    oov_rate: Optional[float] = None,
) -> Stats:
    """Compute document-level statistics from a `ScanResult`."""
    words = scanned.word_count
    if not compute_full:
        return Stats(
            words=words,
            sentences=0,
            mean_word_len=0.0,
            mean_sent_len=0.0,
            lix=0.0,
            ovix=0.0,
            mtld=0.0,
            punct_per_1k={},
            repeated_openers=0,
            oov_rate=oov_rate,
        )

    text = scanned.text
    tokens = scanned.tokens
    # Sentence splitting using boundaries over scanned text
    sent_breaks = [m.end() for m in _SENT_SPLIT.finditer(text)]
    # Group tokens by sentence index in one linear pass
    sent_openers: Counter = Counter()
    sent_count = 0
    break_idx = 0
    n_breaks = len(sent_breaks)
    cur_sent_words: List[str] = []

    alpha_words: List[str] = []
    total_chars = 0
    long_words = 0

    for start, _end, _raw, low in tokens:
        while break_idx < n_breaks and start >= sent_breaks[break_idx]:
            if cur_sent_words:
                sent_count += 1
                if len(cur_sent_words) >= 3:
                    sent_openers[tuple(cur_sent_words[:3])] += 1
                cur_sent_words = []
            break_idx += 1

        cur_sent_words.append(low)
        # Count lexical word length (skip pure digits/punctuation for LIX/OVIX)
        if any(c.isalpha() for c in low):
            alpha_words.append(low)
            wlen = len(low)
            total_chars += wlen
            if wlen > 6:
                long_words += 1

    if cur_sent_words:
        sent_count += 1
        if len(cur_sent_words) >= 3:
            sent_openers[tuple(cur_sent_words[:3])] += 1

    n_alpha = len(alpha_words)
    denom_sent = max(sent_count, 1)
    denom_words = max(words, 1)

    mean_word_len = total_chars / max(n_alpha, 1) if n_alpha else 0.0
    mean_sent_len = words / denom_sent if words else 0.0
    lix = (words / denom_sent) + (100.0 * long_words / max(n_alpha, 1)) if n_alpha else 0.0
    ovix = _compute_ovix(n_alpha, len(set(alpha_words)))
    mtld = _compute_mtld(alpha_words)

    scale = 1000.0 / denom_words
    punct_per_1k = {p: text.count(p) * scale for p in _PUNCT_MARKS}
    repeated_openers = sum(cnt - 1 for cnt in sent_openers.values() if cnt >= 2)

    return Stats(
        words=words,
        sentences=sent_count,
        mean_word_len=mean_word_len,
        mean_sent_len=mean_sent_len,
        lix=lix,
        ovix=ovix,
        mtld=mtld,
        punct_per_1k=punct_per_1k,
        repeated_openers=repeated_openers,
        oov_rate=oov_rate,
    )


def check_consistency(
    scanned: ScanResult,
    rules: Sequence[ConsistencyRule],
    skip_quotes: bool = True,
) -> List[Tuple[int, int, Rule, Optional[str]]]:
    """Flag minority variants when a document mixes alternative spellings (e.g. idag / i dag)."""
    if not rules or not scanned.tokens:
        return []

    text = scanned.text
    tokens = scanned.tokens
    n_tok = len(tokens)

    # Index first word of every variant across all consistency rules
    first_index: Dict[str, List[Tuple[int, int, Tuple[str, ...]]]] = {}
    for r_idx, cr in enumerate(rules):
        for v_idx, (_label, v_toks) in enumerate(cr.variants):
            first_index.setdefault(v_toks[0], []).append((r_idx, v_idx, v_toks))

    # Collect occurrences: occ[r_idx][v_idx] = [(start, end), ...]
    occ: Dict[int, Dict[int, List[Tuple[int, int]]]] = {}

    for i in range(n_tok):
        t_start, t_end, _t_raw, t_low = tokens[i]
        cands = first_index.get(t_low)
        if cands is None:
            continue
        for r_idx, v_idx, v_toks in cands:
            k_len = len(v_toks)
            if i + k_len > n_tok:
                continue
            ok = True
            prev_end = t_end
            for k in range(1, k_len):
                ns, ne, _nr, nl = tokens[i + k]
                if nl != v_toks[k] or not _SPACE_RE.match(text, prev_end, ns):
                    ok = False
                    break
                prev_end = ne
            if not ok:
                continue
            if skip_quotes and "skip_in_quotes" in rules[r_idx].tags and scanned.in_quote(t_start, prev_end):
                continue
            occ.setdefault(r_idx, {}).setdefault(v_idx, []).append((t_start, prev_end))

    marks: List[Tuple[int, int, Rule, Optional[str]]] = []
    for r_idx, by_variant in occ.items():
        if len(by_variant) < 2:
            continue  # consistent!
        cr = rules[r_idx]
        # Winner = most frequent variant (tie-break: earliest occurrence in text)
        winner_v = max(
            by_variant.keys(),
            key=lambda v: (len(by_variant[v]), -by_variant[v][0][0]),
        )
        winner_label = cr.variants[winner_v][0]
        rule_obj = cr.as_rule()
        for v_idx, spans in by_variant.items():
            if v_idx == winner_v:
                continue
            for a, b in spans:
                rep = winner_label
                if text[a:b][:1].isupper() and OPENS.search(text, max(0, a - 8), a):
                    rep = rep[:1].upper() + rep[1:]
                marks.append((a, b, rule_obj, rep))

    return marks
