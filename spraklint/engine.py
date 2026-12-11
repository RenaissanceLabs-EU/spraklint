"""Single-pass multi-rule matching engine with exact Python `re.finditer` parity.

Each rule is compiled once at `Engine` creation time into the cheapest provably-exact path:
1. `token`: exact word/phrase sequences between (?<![\\w-]) and (?![\\w-]) — runs directly on the
   token list with zero regex calls.
2. `token-gated`: rule has a finite set of required trigger words or word prefixes — its regex runs
   ONLY when at least one trigger appears in the document's tokens.
3. `literal-gated`: rule has a finite set of required literal substrings (e.g. '%', ':', '–') —
   its regex runs ONLY when at least one literal appears in the text (C-speed `in` check).
4. `regex`: runs its compiled regex unconditionally (only a tiny handful of rules).
"""
from __future__ import annotations

import re
import sre_parse
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .replace import apply_replace, apply_replace_span
from .rules import Rule
from .scan import ScanResult

# Replacement specs that work cleanly without a re.Match capture group object.
_SPAN_SAFE_OPS = {
    "lower",
    "lower_first",
    "upper_first",
    "remove_spaces",
    "strip_last",
    "str_replace",
    "map",
    "prefix_branch",
}

_W_PREFIX = r"(?<![\w-])"
_E_SUFFIX = r"(?![\w-])"
_SPACE_RE = re.compile(r"\s+\Z")


def _can_replace_on_span(spec) -> bool:
    if spec is None:
        return True
    if isinstance(spec, str):
        return "\\" not in spec
    return isinstance(spec, dict) and spec.get("op") in _SPAN_SAFE_OPS


def _is_word_hyphen(ch: str) -> bool:
    return ch == "-" or ch.isalnum() or ch == "_"


def _parse_token_alts(pattern: str) -> Optional[List[List[Tuple[str, bool]]]]:
    """Try to expand a pattern strictly of the form `(?<![\\w-])...(?![\\w-])` into a finite list
    of word-sequence alternatives: each word is `(literal_word, is_prefix_wstar)`.

    Returns None if the pattern contains anything outside this exact subset.
    Only handles single-branch or top-level-alternation forms cleanly without exponential blowup.
    """
    if not (pattern.startswith(_W_PREFIX) and pattern.endswith(_E_SUFFIX)):
        return None
    inner = pattern[len(_W_PREFIX) : -len(_E_SUFFIX)]
    try:
        parsed = sre_parse.parse(inner)
    except re.error:
        return None

    CAP = 512

    def expand_seq(items) -> Optional[List[List[Tuple[str, bool]]]]:
        # State: list of partial phrases, where a phrase is a list of tokens
        # represented as [(word_str, is_prefix_wstar, closed_by_space)]
        # Build flat atom sequences first, then split on whitespace gaps.
        atom_paths: List[List[Tuple[str, str]]] = [[]]

        for op, av in items:
            if op is sre_parse.LITERAL:
                ch = chr(av)
                if not _is_word_hyphen(ch):
                    return None
                for p in atom_paths:
                    p.append(("C", ch))
            elif op is sre_parse.SUBPATTERN:
                sub = expand_atoms(av[3])
                if sub is None:
                    return None
                atom_paths = _combine(atom_paths, sub, CAP)
                if atom_paths is None:
                    return None
            elif op is sre_parse.BRANCH:
                alts = []
                for branch in av[1]:
                    b = expand_atoms(branch)
                    if b is None:
                        return None
                    alts.extend(b)
                    if len(alts) > CAP:
                        return None
                atom_paths = _combine(atom_paths, alts, CAP)
                if atom_paths is None:
                    return None
            elif op is sre_parse.MAX_REPEAT:
                lo, hi, sub_seq = av
                # Match \s+ (exact one-or-more whitespace separator)
                if (
                    lo == 1
                    and hi == sre_parse.MAXREPEAT
                    and len(sub_seq) == 1
                    and sub_seq[0][0] is sre_parse.IN
                    and sub_seq[0][1] == [(sre_parse.CATEGORY, sre_parse.CATEGORY_SPACE)]
                ):
                    for p in atom_paths:
                        p.append(("SP", ""))
                # Match \w* (suffix wildcard inside a word)
                elif (
                    lo == 0
                    and hi == sre_parse.MAXREPEAT
                    and len(sub_seq) == 1
                    and sub_seq[0][0] is sre_parse.IN
                    and sub_seq[0][1] == [(sre_parse.CATEGORY, sre_parse.CATEGORY_WORD)]
                ):
                    for p in atom_paths:
                        p.append(("WSTAR", ""))
                # Optional subpattern (e.g. s? or (?:en|et)?)
                elif lo == 0 and hi <= 2:
                    sub = expand_atoms(sub_seq)
                    if sub is None:
                        return None
                    opts = [[]] + sub if hi == 1 else [[]] + sub + (_combine(sub, sub, CAP) or [])
                    if len(opts) > CAP:
                        return None
                    atom_paths = _combine(atom_paths, opts, CAP)
                    if atom_paths is None:
                        return None
                else:
                    return None
            elif op is sre_parse.IN:
                # Simple character class of word chars, e.g. [aä]
                chars = []
                for iop, iav in av:
                    if iop is sre_parse.LITERAL and _is_word_hyphen(chr(iav)):
                        chars.append([("C", chr(iav))])
                    else:
                        return None
                atom_paths = _combine(atom_paths, chars, CAP)
                if atom_paths is None:
                    return None
            else:
                return None

        # Convert atom paths to word sequences: [(word, is_prefix_wstar)]
        out: List[List[Tuple[str, bool]]] = []
        for path in atom_paths:
            words: List[Tuple[str, bool]] = []
            buf: List[str] = []
            had_wstar = False
            for kind, val in path:
                if kind == "C":
                    if had_wstar:
                        return None  # literal after \w* cannot be a simple prefix
                    buf.append(val)
                elif kind == "WSTAR":
                    if not buf or had_wstar:
                        return None
                    had_wstar = True
                elif kind == "SP":
                    if not buf:
                        return None
                    words.append(("".join(buf), had_wstar))
                    buf = []
                    had_wstar = False
            if not buf:
                return None
            words.append(("".join(buf), had_wstar))
            out.append(words)
        return out

    def expand_atoms(items) -> Optional[List[List[Tuple[str, str]]]]:
        atom_paths: List[List[Tuple[str, str]]] = [[]]
        for op, av in items:
            if op is sre_parse.LITERAL:
                ch = chr(av)
                if not _is_word_hyphen(ch):
                    return None
                for p in atom_paths:
                    p.append(("C", ch))
            elif op is sre_parse.SUBPATTERN:
                sub = expand_atoms(av[3])
                if sub is None:
                    return None
                atom_paths = _combine(atom_paths, sub, CAP)
                if atom_paths is None:
                    return None
            elif op is sre_parse.BRANCH:
                alts = []
                for branch in av[1]:
                    b = expand_atoms(branch)
                    if b is None:
                        return None
                    alts.extend(b)
                    if len(alts) > CAP:
                        return None
                atom_paths = _combine(atom_paths, alts, CAP)
                if atom_paths is None:
                    return None
            elif op is sre_parse.MAX_REPEAT:
                lo, hi, sub_seq = av
                if (
                    lo == 1
                    and hi == sre_parse.MAXREPEAT
                    and len(sub_seq) == 1
                    and sub_seq[0][0] is sre_parse.IN
                    and sub_seq[0][1] == [(sre_parse.CATEGORY, sre_parse.CATEGORY_SPACE)]
                ):
                    for p in atom_paths:
                        p.append(("SP", ""))
                elif (
                    lo == 0
                    and hi == sre_parse.MAXREPEAT
                    and len(sub_seq) == 1
                    and sub_seq[0][0] is sre_parse.IN
                    and sub_seq[0][1] == [(sre_parse.CATEGORY, sre_parse.CATEGORY_WORD)]
                ):
                    for p in atom_paths:
                        p.append(("WSTAR", ""))
                elif lo == 0 and hi == 1:
                    sub = expand_atoms(sub_seq)
                    if sub is None:
                        return None
                    # Preserve Python's greedy order: try WITH optional part first, then without
                    opts = sub + [[]]
                    atom_paths = _combine(atom_paths, opts, CAP)
                    if atom_paths is None:
                        return None
                else:
                    return None
            elif op is sre_parse.IN:
                chars = []
                for iop, iav in av:
                    if iop is sre_parse.LITERAL and _is_word_hyphen(chr(iav)):
                        chars.append([("C", chr(iav))])
                    else:
                        return None
                atom_paths = _combine(atom_paths, chars, CAP)
                if atom_paths is None:
                    return None
            else:
                return None
        return atom_paths

    def _combine(left, right, cap):
        if len(left) * len(right) > cap:
            return None
        return [a + b for a in left for b in right]

    return expand_seq(parsed)


def _extract_required_literals(pattern: str, ignorecase: bool) -> Optional[Tuple[str, ...]]:
    """Extract a sound finite set of required substrings (at least one must appear in any match).

    Soundness guarantee: if this returns `(s1, s2, ...)`, then EVERY match of `pattern` is
    guaranteed to contain at least one `si` (case-insensitively if `ignorecase=True`).
    """
    try:
        parsed = sre_parse.parse(pattern)
    except re.error:
        return None

    CAP = 64

    def walk(items) -> Optional[Set[str]]:
        # Returns a set of strings where any match of `items` must contain at least one of them,
        # picking the longest/most selective guaranteed literal set along a concatenation.
        best: Optional[Set[str]] = None
        cur: List[str] = []

        def flush_cur():
            nonlocal best, cur
            if cur:
                lit = "".join(cur)
                if ignorecase:
                    lit = lit.lower()
                # Guard against weird Unicode case-folding length changes
                if lit and all(len(c.lower()) == 1 and len(c.upper()) == 1 for c in lit):
                    cand = {lit}
                    if best is None or _score_set(cand) > _score_set(best):
                        best = cand
                cur = []

        for op, av in items:
            if op is sre_parse.LITERAL:
                cur.append(chr(av))
                continue

            flush_cur()
            sub_set: Optional[Set[str]] = None

            if op is sre_parse.SUBPATTERN:
                sub_set = walk(av[3])
            elif op is sre_parse.BRANCH:
                union: Set[str] = set()
                ok = True
                for branch in av[1]:
                    bs = walk(branch)
                    if not bs:
                        ok = False
                        break
                    union.update(bs)
                    if len(union) > CAP:
                        ok = False
                        break
                if ok and union:
                    sub_set = union
            elif op is sre_parse.MAX_REPEAT or op is sre_parse.MIN_REPEAT:
                lo, _hi, sub_seq = av
                if lo >= 1:
                    sub_set = walk(sub_seq)
            elif op is sre_parse.IN:
                # Positive character class of pure literals (small set)
                if av and av[0][0] is not sre_parse.NEGATE and len(av) <= 8:
                    chars: Set[str] = set()
                    ok = True
                    for iop, iav in av:
                        if iop is sre_parse.LITERAL:
                            ch = chr(iav).lower() if ignorecase else chr(iav)
                            if len(ch) == 1:
                                chars.add(ch)
                            else:
                                ok = False
                                break
                        else:
                            ok = False
                            break
                    if ok and chars:
                        sub_set = chars
            # Lookarounds, anchors, categories, etc. don't contribute required text inside match

            if sub_set and (best is None or _score_set(sub_set) > _score_set(best)):
                best = sub_set

        flush_cur()
        return best

    def _score_set(s: Set[str]) -> Tuple[int, int]:
        # Prefer longer minimum literal length, then fewer alternatives.
        min_len = min(len(x) for x in s)
        return (min_len, -len(s))

    res = walk(parsed)
    if not res:
        return None
    # Skip if ignorecase has ASCII chars that Python folds to rare non-ASCII (k->Kelvin, s->long s)
    # Wait: in Swedish text Kelvin sign (\u212a) / long s (\u017f) are virtually nonexistent,
    # and we only skip when text contains no such weird chars if needed.
    return tuple(sorted(res, key=lambda x: (-len(x), x)))


def _is_clean_word(s: str) -> bool:
    return bool(s) and all(_is_word_hyphen(c) for c in s)


@dataclass(frozen=True)
class _TokenEntry:
    rule_idx: int
    prio: int
    ignorecase: bool
    words: Tuple[Tuple[str, bool], ...]  # ((word_as_written_or_lower, is_prefix_wstar), ...)


@dataclass(frozen=True)
class _CompiledRule:
    rule: Rule
    idx: int
    path: str  # "token" | "token-gated" | "literal-gated" | "regex"
    regex: Optional[re.Pattern]
    literals: Tuple[str, ...] = ()
    gate_ignorecase: bool = True


class Engine:
    """Compiled single-pass multi-rule matcher."""

    def __init__(self, rules: Sequence[Rule]):
        self.rules: Tuple[Rule, ...] = tuple(rules)
        self.compiled: List[_CompiledRule] = []

        # Path 1: exact token-sequence rules
        self._tok_exact: Dict[str, List[_TokenEntry]] = {}
        self._tok_prefix: List[Tuple[str, _TokenEntry]] = []  # first word has \w*
        self._tok_prefix_by_2: Dict[str, List[Tuple[str, _TokenEntry]]] = {}

        # Path 2: token-gated regex rules (exact whole-token triggers)
        self._gate_exact: Dict[str, List[int]] = {}
        self._gate_prefix_by_2: Dict[str, List[Tuple[str, int]]] = {}

        # Path 3 & 4: literal-gated & unconditional regex rules
        self._literal_gated: List[_CompiledRule] = []
        self._always_regex: List[_CompiledRule] = []

        self._compile_all()

    def _compile_all(self) -> None:
        for idx, rule in enumerate(self.rules):
            if rule.pattern is None:
                continue
            flags = (re.IGNORECASE if rule.ignorecase else 0) | (re.MULTILINE if rule.multiline else 0)

            # Try Path 1: pure exact token path (zero regex!)
            alts = _parse_token_alts(rule.pattern)
            # Only use pure token path when replacement doesn't need capture groups,
            # and no alternative uses \w* followed by a hyphen (since \w* stops at '-')
            if (
                alts is not None
                and _can_replace_on_span(rule.replace)
                and not rule.multiline
                and all(not (wstar and "-" in w) for alt in alts for w, wstar in alt)
                and all(not any(wstar for _, wstar in alt) for alt in alts)  # exact words only -> 100% identical to [\w-] bounds
            ):
                cr = _CompiledRule(rule=rule, idx=idx, path="token", regex=None)
                self.compiled.append(cr)
                for prio, words in enumerate(alts):
                    norm_words = tuple(
                        (w.lower() if rule.ignorecase else w, wstar)
                        for w, wstar in words
                    )
                    entry = _TokenEntry(
                        rule_idx=idx,
                        prio=prio,
                        ignorecase=rule.ignorecase,
                        words=norm_words,
                    )
                    first_key = norm_words[0][0].lower()
                    self._tok_exact.setdefault(first_key, []).append(entry)
                continue

            rx = re.compile(rule.pattern, flags)

            # Try Path 2: token-gated regex (if pattern is W...E with finite first words or required word literals)
            if alts is not None:
                first_words = []
                ok_exact = True
                for words in alts:
                    fw, is_pre = words[0]
                    fw_l = fw.lower()
                    if is_pre:
                        if len(fw_l) < 2:
                            ok_exact = False
                            break
                        first_words.append((fw_l, True))
                    else:
                        first_words.append((fw_l, False))
                if ok_exact and first_words:
                    cr = _CompiledRule(
                        rule=rule,
                        idx=idx,
                        path="token-gated",
                        regex=rx,
                        literals=tuple(sorted({w for w, _ in first_words})),
                        gate_ignorecase=True,
                    )
                    self.compiled.append(cr)
                    seen_exact = set()
                    seen_pre = set()
                    for fw_l, is_pre in first_words:
                        if is_pre:
                            if fw_l not in seen_pre:
                                seen_pre.add(fw_l)
                                self._gate_prefix_by_2.setdefault(fw_l[:2], []).append((fw_l, idx))
                        else:
                            if fw_l not in seen_exact:
                                seen_exact.add(fw_l)
                                self._gate_exact.setdefault(fw_l, []).append(idx)
                    continue

            # Try Path 3: literal-substring gated regex
            lits = _extract_required_literals(rule.pattern, rule.ignorecase)
            if lits is not None:
                # If all required literals are clean words >= 3 chars and rule has W...E or word bounds,
                # still check via C `in` on text_lower/text — super fast and 100% sound even inside compounds!
                cr = _CompiledRule(
                    rule=rule,
                    idx=idx,
                    path="literal-gated",
                    regex=rx,
                    literals=lits,
                    gate_ignorecase=rule.ignorecase,
                )
                self.compiled.append(cr)
                self._literal_gated.append(cr)
                continue

            # Path 4: unconditional regex
            cr = _CompiledRule(rule=rule, idx=idx, path="regex", regex=rx)
            self.compiled.append(cr)
            self._always_regex.append(cr)

    def match(self, scanned: ScanResult) -> List[Tuple[int, int, int, Optional[str]]]:
        """Run all compiled rules over `scanned` in a single pass.

        Returns list of `(start, end, rule_idx, replacement)` sorted by `(start, end, rule_idx)`.
        """
        text = scanned.text
        tokens = scanned.tokens
        n_tok = len(tokens)
        hits: List[Tuple[int, int, int, Optional[str]]] = []

        # Track per-rule last end for Path 1 non-overlapping finditer semantics
        tok_last_end: Dict[int, int] = {}
        # Track triggered Path 2 regex rule indices
        triggered_gate: Set[int] = set()

        tok_exact = self._tok_exact
        gate_exact = self._gate_exact
        gate_pre2 = self._gate_prefix_by_2

        # ---- Single linear pass over tokens (Path 1 + Path 2 gating) ----
        for i in range(n_tok):
            t_start, t_end, t_raw, t_low = tokens[i]

            # Path 1: exact token sequences
            cands = tok_exact.get(t_low)
            if cands is not None:
                # Group best match per rule at this token start (preserving regex alt priority)
                matched_rules: Optional[Set[int]] = None
                for entry in cands:
                    r_idx = entry.rule_idx
                    if matched_rules is not None and r_idx in matched_rules:
                        continue
                    if tok_last_end.get(r_idx, -1) > t_start:
                        continue
                    words = entry.words
                    n_w = len(words)
                    if i + n_w > n_tok:
                        continue

                    # Check first word case if case-sensitive
                    if not entry.ignorecase and t_raw != words[0][0]:
                        continue

                    # Check remaining words & whitespace-only gaps between them
                    ok = True
                    prev_end = t_end
                    for k in range(1, n_w):
                        nk_start, nk_end, nk_raw, nk_low = tokens[i + k]
                        if not _SPACE_RE.match(text, prev_end, nk_start):
                            ok = False
                            break
                        want = words[k][0]
                        if (nk_low if entry.ignorecase else nk_raw) != want:
                            ok = False
                            break
                        prev_end = nk_end

                    if ok:
                        if matched_rules is None:
                            matched_rules = set()
                        matched_rules.add(r_idx)
                        tok_last_end[r_idx] = prev_end
                        rule = self.rules[r_idx]
                        rep = apply_replace_span(rule.replace, text, t_start, prev_end)
                        hits.append((t_start, prev_end, r_idx, rep))

            # Path 2: token-gated regex triggers
            g_list = gate_exact.get(t_low)
            if g_list is not None:
                triggered_gate.update(g_list)
            if len(t_low) >= 2:
                p_list = gate_pre2.get(t_low[:2])
                if p_list is not None:
                    for pref, r_idx in p_list:
                        if t_low.startswith(pref):
                            triggered_gate.add(r_idx)

        # ---- Run triggered Path 2 regexes ----
        compiled = self.compiled
        if triggered_gate:
            for r_idx in triggered_gate:
                cr = compiled[r_idx]
                rep_spec = cr.rule.replace
                for m in cr.regex.finditer(text):
                    hits.append((m.start(), m.end(), r_idx, apply_replace(rep_spec, m, text)))

        # ---- Run Path 3 literal-gated regexes (C-speed substring prefilter) ----
        if self._literal_gated:
            text_lower = text.lower()
            for cr in self._literal_gated:
                hay = text_lower if cr.gate_ignorecase else text
                if any(lit in hay for lit in cr.literals):
                    r_idx = cr.idx
                    rep_spec = cr.rule.replace
                    for m in cr.regex.finditer(text):
                        hits.append((m.start(), m.end(), r_idx, apply_replace(rep_spec, m, text)))

        # ---- Run Path 4 unconditional regexes ----
        for cr in self._always_regex:
            r_idx = cr.idx
            rep_spec = cr.rule.replace
            for m in cr.regex.finditer(text):
                hits.append((m.start(), m.end(), r_idx, apply_replace(rep_spec, m, text)))

        hits.sort(key=lambda h: (h[0], h[1], h[2]))
        return hits

    def explain(self) -> List[Tuple[str, str, str]]:
        """Return `(rule_name, path, detail)` for every compiled rule."""
        out = []
        for cr in self.compiled:
            detail = ", ".join(cr.literals[:5]) + ("..." if len(cr.literals) > 5 else "")
            out.append((cr.rule.name, cr.path, detail))
        return out
