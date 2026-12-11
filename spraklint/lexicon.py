"""Scope 3 (optional): zero-ML static Swedish lexicon checks powered by SALDO.

Source & License:
  SALDO's morphology (`saldom.xml`), Språkbanken Text, University of Gothenburg.
  License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
  DOI: https://doi.org/10.23695/agcm-ny22
  Resource: https://spraakbanken.gu.se/en/resources/saldom

Compiled into `spraklint/data/saldo.tsv` via `tools/build_saldo.py`.

Human-readable TSV format (`word<TAB>tag1,tag2,...`, `#` comment headers):
  nu  (NOUN_UTR)   : common-gender (en) noun singular indefinite
  nn  (NOUN_NEU)   : neuter-gender (ett) noun singular indefinite
  ndn (NOUN_DEF_N) : definite neuter (ett) noun singular (e.g. "landskapet")
  no  (NOUN_OTHER) : other noun form (plural, genitive, definite uter, etc.)
  vi  (VERB_INF)   : verb infinitive (e.g. "cykla", "skriva")
  vf  (VERB_FIN)   : verb finite present/past tense (e.g. "skriver", "cyklar")
  vo  (VERB_OTHER) : other verb form (supine, imperative, participle)
  au  (ADJ_UTR)    : adjective indefinite singular uter (e.g. "stor")
  an  (ADJ_NEU)    : adjective indefinite singular neuter (e.g. "stort")
  ao  (ADJ_OTHER)  : other adjective form (definite/plural/comp/superl, e.g. "vita")
  o   (OTHER_POS)  : adverb, pronoun, preposition, conjunction, proper name, etc.
  cmp              : known closed Swedish compound noun
  ci               : SALDO compound-initial stem (e.g. "söndags", "video")
"""
from __future__ import annotations

import functools
import gzip
import json
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Tuple, Union

from .rules import DATA_DIR, Rule
from .scan import ScanResult

NOUN_UTR = 1
NOUN_NEU = 2
NOUN_DEF_N = 4
NOUN_OTHER = 8
VERB_INF = 16
VERB_FIN = 32
VERB_OTHER = 64
ADJ_UTR = 128
ADJ_NEU = 256
ADJ_OTHER = 512
OTHER_POS = 1024

BUNDLED_SALDO = DATA_DIR / "saldo.tsv"
BUNDLED_NYORD = DATA_DIR / "nyord.tsv"
BUNDLED_EXTRA = DATA_DIR / "lexicon_extra.tsv"

FLAG_TAGS: Tuple[Tuple[int, str], ...] = (
    (NOUN_UTR, "nu"),
    (NOUN_NEU, "nn"),
    (NOUN_DEF_N, "ndn"),
    (NOUN_OTHER, "no"),
    (VERB_INF, "vi"),
    (VERB_FIN, "vf"),
    (VERB_OTHER, "vo"),
    (ADJ_UTR, "au"),
    (ADJ_NEU, "an"),
    (ADJ_OTHER, "ao"),
    (OTHER_POS, "o"),
)
TAG_TO_BIT: Dict[str, int] = {tag: bit for bit, tag in FLAG_TAGS}

SALDO_CITATION = (
    "SALDO's morphology (Språkbanken Text, University of Gothenburg, CC BY 4.0, "
    "doi:10.23695/agcm-ny22, spraakbanken.gu.se/en/resources/saldom)."
)

# Function / glue words that should never be merged into a closed compound with their neighbor.
_COMPOUND_STOP = frozenset({
    "i", "på", "av", "om", "för", "med", "till", "från", "vid", "mot", "under", "över", "utan", "mellan",
    "en", "ett", "den", "det", "de", "dem", "som", "och", "eller", "men", "att", "inte", "är", "var",
    "har", "hade", "kan", "ska", "skall", "vill", "får", "fick", "blir", "blev", "nya", "ny",
    "jag", "du", "han", "hon", "vi", "ni", "sig", "sin", "sitt", "sina", "min", "mitt", "din", "ditt",
    "vår", "vårt", "er", "ert", "hans", "hennes", "deras", "här", "där", "nu", "då", "så", "än", "ju",
    "nog", "väl", "också", "även", "bara", "redan", "alltid", "aldrig", "mycket", "mer", "mest", "helt",
    "all", "allt", "alla", "många", "flera", "någon", "något", "några", "ingen", "inget", "inga",
    "varje", "samma", "andra", "första", "hela", "stora", "lilla", "gamla", "goda", "bra",
})

# Pairs that are valid written apart in Swedish even though a closed compound also exists in SALDO.
_WEEKDAYS = frozenset({"måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag"})
_TIMES_OF_DAY = frozenset({"morgon", "förmiddag", "eftermiddag", "kväll", "natt", "morgonen", "kvällen", "natten"})

# Determiners/possessives before a noun ending in -s that indicate a possessive genitive
# (e.g. "ett fartygs kurs", "sin barndoms stad", "min farfars far") rather than a split compound.
_GENITIVE_DETS = frozenset({
    "en", "ett", "min", "mitt", "mina", "din", "ditt", "dina", "sin", "sitt", "sina",
    "hans", "hennes", "deras", "dess", "vår", "vårt", "våra", "er", "ert", "era",
    "denna", "detta", "dessa", "varje", "någon", "något", "ingen", "inget",
})

RULE_SPLIT_COMPOUND = Rule(
    name="sv.lexicon.split_compound",
    book="lexicon",
    pattern=None,
    ignorecase=True,
    multiline=False,
    replace=None,
    why="Likely split compound (särskrivning): write the compound as one word.",
    example="Han lämnade bilen på en bil verkstad.",
    source=SALDO_CITATION,
    fault=True,
    tags=("advice",),
)

RULE_GENDER = Rule(
    name="sv.lexicon.gender",
    book="lexicon",
    pattern=None,
    ignorecase=True,
    multiline=False,
    replace=None,
    why='Article/gender mismatch ("en"/"ett" or "den"/"det") with an unambiguous Swedish noun or adjective.',
    example="Hon fick en paket i dag.",
    source=SALDO_CITATION,
    fault=True,
    tags=(),
)

RULE_ATT_FINITE = Rule(
    name="sv.lexicon.att_finite_verb",
    book="lexicon",
    pattern=None,
    ignorecase=True,
    multiline=False,
    replace=None,
    why='Finite verb form after infinitive marker "att" (expected infinitive).',
    example="Han försöker att skriver en bok.",
    source=SALDO_CITATION,
    fault=True,
    tags=("advice",),
)

LEXICON_RULES = (RULE_SPLIT_COMPOUND, RULE_GENDER, RULE_ATT_FINITE)


class Lexicon:
    """In-memory static Swedish morphological lookup table (zero ML)."""

    def __init__(
        self,
        words: Dict[str, int],
        compounds: FrozenSet[str] = frozenset(),
        ci_stems: FrozenSet[str] = frozenset(),
        metadata: Optional[dict] = None,
    ):
        self.words = words
        self.compounds = compounds
        self.ci_stems = ci_stems
        self.metadata = metadata or {}

    @classmethod
    def _parse_tsv(cls, p: Path, words: Dict[str, int], compounds: set, ci_stems: set, metadata: Dict[str, str]) -> None:
        tag_map = TAG_TO_BIT
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                if not line or line[0] == "\n":
                    continue
                if line[0] == "#":
                    body = line[1:].strip()
                    if ":" in body:
                        k, v = body.split(":", 1)
                        metadata.setdefault(k.strip().lower().replace(" ", "_"), v.strip())
                    continue
                parts = line.rstrip("\n").split("\t")
                w = parts[0].strip().lower()
                if not w:
                    continue
                fs = parts[1] if len(parts) > 1 else "o"
                bits = 0
                for tok in fs.split(","):
                    tok = tok.strip()
                    if not tok:
                        continue
                    if tok == "cmp":
                        compounds.add(w)
                    elif tok == "ci":
                        ci_stems.add(w)
                    else:
                        bits |= tag_map[tok]
                if bits:
                    words[w] = words.get(w, 0) | bits

    @classmethod
    def load(
        cls,
        path: Union[str, Path] = BUNDLED_SALDO,
        extra_paths: Tuple[Union[str, Path], ...] = (),
    ) -> "Lexicon":
        p = Path(path)
        if p.suffix == ".tsv":
            words: Dict[str, int] = {}
            compounds: set = set()
            ci_stems: set = set()
            metadata: Dict[str, str] = {}
            cls._parse_tsv(p, words, compounds, ci_stems, metadata)
            # Auto-load bundled Nyordslistan + supplemental overlay when loading bundled SALDO
            extras = list(extra_paths)
            if p == BUNDLED_SALDO:
                for bundled in (BUNDLED_EXTRA, BUNDLED_NYORD):
                    if bundled.exists() and bundled not in extras:
                        extras.insert(0, bundled)
            for ep in extras:
                ep_path = Path(ep)
                if ep_path.exists():
                    cls._parse_tsv(ep_path, words, compounds, ci_stems, {})
            return cls(
                words=words,
                compounds=frozenset(compounds),
                ci_stems=frozenset(ci_stems),
                metadata=metadata,
            )

        if p.suffix == ".gz":
            with gzip.open(p, "rt", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = json.loads(p.read_text(encoding="utf-8"))
        words = {k.lower(): int(v) for k, v in data.get("words", {}).items()}
        compounds = {w.lower() for w in data.get("compounds", ())}
        ci_stems = {w.lower() for w in data.get("ci", ())}
        for ep in extra_paths:
            ep_path = Path(ep)
            if ep_path.exists():
                cls._parse_tsv(ep_path, words, compounds, ci_stems, {})
        return cls(
            words=words,
            compounds=frozenset(compounds),
            ci_stems=frozenset(ci_stems),
            metadata=data.get("metadata", {}),
        )

    def is_known_word(self, word: str) -> bool:
        """Return True if `word` is in SALDO or decomposes cleanly as a productive Swedish compound."""
        w = word.lower()
        if w in self.words or w in self.compounds:
            return True
        # Productive Swedish compound decomposition using SALDO's official compound-initial
        # stems (`ci`, which already encode Swedish linking -s- such as "söndags", "barndoms").
        n = len(w)
        if n < 6 or not w.isalpha():
            return False
        words = self.words
        ci = self.ci_stems
        for cut in range(3, n - 2):
            if w[:cut] in ci and w[cut:] in words:
                return True
        return False

    def oov_rate(self, scanned: ScanResult) -> float:
        """Fraction of lowercase/non-proper alphabetic words not recognized by SALDO (including compounds)."""
        total = 0
        oov = 0
        for i, (_s, _e, raw, low) in enumerate(scanned.tokens):
            if not raw.isalpha() or len(low) <= 1:
                continue
            # Skip likely mid-sentence proper names (capitalized not at start)
            if i > 0 and raw[0].isupper() and not raw.isupper():
                continue
            total += 1
            if not self.is_known_word(low):
                oov += 1
        return oov / total if total else 0.0

    def _is_split_compound(self, i: int, tokens: Tuple[Tuple[int, int, str, str], ...], text: str) -> bool:
        """Return True if tokens[i] + tokens[i+1] form a known closed SALDO compound."""
        if i + 1 >= len(tokens) or not self.compounds:
            return False
        s1, e1, _r1, w1 = tokens[i]
        s2, _e2, r2, w2 = tokens[i + 1]
        gap = text[e1:s2]
        if not gap or not gap.isspace():
            return False
        if (
            len(w1) < 3
            or len(w2) < 3
            or not w1.isalpha()
            or not w2.isalpha()
            or w1 in _COMPOUND_STOP
            or w2 in _COMPOUND_STOP
            or (w1 in _WEEKDAYS and w2 in _TIMES_OF_DAY)
            or r2[0].isupper()
        ):
            return False
        if (w1 + w2) not in self.compounds:
            return False
        f1 = self.words.get(w1, 0)
        if not f1 or (f1 & (VERB_FIN | VERB_INF | ADJ_UTR | ADJ_NEU | ADJ_OTHER | OTHER_POS)):
            return False
        # Guard against pure possessive genitives: "ett fartygs kurs", "sin barndoms stad", "min farfars far"
        # (f1 has no nominative singular NOUN_UTR/NOUN_NEU, unlike base -s nouns like "en glas kanna")
        if w1.endswith("s") and i > 0 and not (f1 & (NOUN_UTR | NOUN_NEU)):
            _ps, pe, _pr, pw = tokens[i - 1]
            if pw in _GENITIVE_DETS and text[pe:s1].isspace():
                return False
        # Guard w2 as well: must be a noun (blocks "konst när"), and skip plural-only verb homographs
        # like "kretsar" ("kultur kretsar") while keeping true singular nouns like "sås" ("dill sås").
        f2 = self.words.get(w2, 0)
        if not (f2 & (NOUN_UTR | NOUN_NEU | NOUN_DEF_N | NOUN_OTHER)):
            return False
        if (f2 & VERB_FIN) and not (f2 & (NOUN_UTR | NOUN_NEU)):
            return False
        return True

    def check(self, scanned: ScanResult) -> List[Tuple[int, int, Rule, Optional[str]]]:
        """Run high-precision, zero-ML lexicon checks over `scanned.tokens`."""
        tokens = scanned.tokens
        n = len(tokens)
        words = self.words
        text = scanned.text
        hits: List[Tuple[int, int, Rule, Optional[str]]] = []

        for i in range(n - 1):
            s1, e1, r1, w1 = tokens[i]
            s2, e2, r2, w2 = tokens[i + 1]
            gap = text[e1:s2]
            if not gap or not gap.isspace():
                continue

            f2 = words.get(w2, 0)

            # 1a. Unambiguous indefinite article + noun gender mismatch:
            # "en" + purely neuter noun (e.g. "en paket"), "ett" + purely uter noun (e.g. "ett slipmaskin")
            # Lookahead guard: if w2 + w3 is a split compound (e.g. "en djur läkare" -> "en djurläkare"),
            # defer to split_compound first so the compound's true head noun determines gender.
            if w1 == "en" and (f2 & NOUN_NEU) and not (f2 & ~(NOUN_NEU | NOUN_OTHER)):
                if not self._is_split_compound(i + 1, tokens, text):
                    rep = ("Ett " if r1[0].isupper() else "ett ") + r2
                    hits.append((s1, e2, RULE_GENDER, rep))
                continue
            if w1 == "ett" and (f2 & NOUN_UTR) and not (f2 & ~(NOUN_UTR | NOUN_OTHER)):
                if not self._is_split_compound(i + 1, tokens, text):
                    rep = ("En " if r1[0].isupper() else "en ") + r2
                    hits.append((s1, e2, RULE_GENDER, rep))
                continue

            # 1b. Unambiguous definite article + adjective + definite neuter noun:
            # e.g. "den vita landskapet" -> "det vita landskapet"
            # Guard: skip prepositions/function words like "på" ("den på kontoret"), which SALDO also tags as adj.
            if (
                w1 == "den"
                and i + 2 < n
                and w2 not in _COMPOUND_STOP
                and (f2 & ADJ_OTHER)
                and not (f2 & VERB_FIN)
            ):
                s3, e3, r3, w3 = tokens[i + 2]
                gap2 = text[e2:s3]
                if gap2 and gap2.isspace():
                    f3 = words.get(w3, 0)
                    if (f3 & NOUN_DEF_N) and not (f3 & ~(NOUN_DEF_N | NOUN_OTHER)):
                        rep = ("Det " if r1[0].isupper() else "det ") + r2 + gap2 + r3
                        hits.append((s1, e3, RULE_GENDER, rep))
                        continue

            # 1c. Unambiguous indefinite article + adjective + noun gender mismatch:
            # e.g. "En mekaniskt tangentbord" -> "Ett mekaniskt tangentbord"
            if w1 == "en" and i + 2 < n and f2 == ADJ_NEU:
                s3, e3, r3, w3 = tokens[i + 2]
                gap2 = text[e2:s3]
                if gap2 and gap2.isspace():
                    f3 = words.get(w3, 0)
                    if (f3 & (NOUN_NEU | NOUN_UTR)) and not (
                        f3 & (VERB_FIN | VERB_INF | VERB_OTHER | ADJ_UTR | ADJ_NEU | ADJ_OTHER | OTHER_POS)
                    ):
                        rep = None
                        if (f3 & NOUN_NEU) and not (f3 & NOUN_UTR):
                            rep = ("Ett " if r1[0].isupper() else "ett ") + r2 + gap2 + r3
                        hits.append((s1, e3, RULE_GENDER, rep))
                        continue
            if w1 == "ett" and i + 2 < n and f2 == ADJ_UTR:
                s3, e3, r3, w3 = tokens[i + 2]
                gap2 = text[e2:s3]
                if gap2 and gap2.isspace():
                    f3 = words.get(w3, 0)
                    if (f3 & (NOUN_NEU | NOUN_UTR)) and not (f3 & (VERB_FIN | VERB_INF | OTHER_POS)):
                        rep = None
                        if (f3 & NOUN_UTR) and not (f3 & NOUN_NEU):
                            rep = ("En " if r1[0].isupper() else "en ") + r2 + gap2 + r3
                        hits.append((s1, e3, RULE_GENDER, rep))
                        continue

            # 2. Unambiguous finite verb immediately after "att" (never infinitive, noun, or other POS)
            # Guard: skip capitalized proper names that happen to match a Swedish verb (e.g. "att Ammar", "att Diar").
            if w1 == "att" and f2 == VERB_FIN and not r2[0].isupper():
                hits.append((s1, e2, RULE_ATT_FINITE, None))
                continue

            # 3. Split compound (särskrivning): two content words whose concatenation is a known SALDO compound
            if self._is_split_compound(i, tokens, text):
                rep = r1 + r2
                hits.append((s1, e2, RULE_SPLIT_COMPOUND, rep))

        return hits


@functools.lru_cache(maxsize=4)
def load_lexicon(path: Union[str, Path] = BUNDLED_SALDO) -> Lexicon:
    """Cached loader for a compiled SALDO lexicon."""
    return Lexicon.load(path)
