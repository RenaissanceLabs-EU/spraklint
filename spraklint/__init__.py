"""spraklint marks what is off in a Swedish text.

A feature measures: it finds places in a text. Whether such a place is bad is
said in one of two ways.

By the book: a style book says so. Every hit is a fault, and faults are counted.
Such a feature has `fault=True`, and its `source` is the book's sentence.

    >>> r = check("Priset steg 25 % i går.")
    >>> [(m.text, m.feature.name) for m in r.faults]
    [('25 %', 'sv.tt.percent')]
    >>> r.score            # faults for each 1000 words
    200.0

Where the book also says what to write, the mark carries it as its replacement.

    >>> r.faults[0].replacement
    '25 procent'

By the data: nobody says so. The feature was counted in two piles of text
(`fit.py`), and each hit leans the text toward the pile where it is more
common. The sum is the text's leaning: above 0 toward the named pile, below 0
away from it, 0 is balance.

    >>> check("Det är ju så man gör, tycker jag.").leaning["translated"] < 0
    True
    >>> check("Jag skulle vilja peka på det faktum att vi kommer att rösta.").leaning["translated"] > 0
    True

A feature may carry tags: free labels, each said once in `sv.TAGS`. They say
what a feature is about, never how it is judged. `only` and `skip` take a tag
as well as the start of a name.

    >>> check("Tränaren fick sparken i går.").score, check("Tränaren fick sparken i går.", skip=["advice"]).score
    (200.0, 0.0)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Callable, NamedTuple

# A word is a run of letters and digits; one . , : ' or - inside it stays inside,
# so "1.000", "18:30" and "EU-länder" are one word each.
WORD = re.compile(r"\w+(?:[.,:'’-]\w+)*")

# What fit.py wrote: {leaning: {"against": the other pile, "rates": {feature: [against, toward]}}}.
# Beside them, for the record and read by no code: "piles", "words", "heldout".
SV_JSON = Path(__file__).with_name("sv.json")
FITTED = json.loads(SV_JSON.read_text(encoding="utf-8")) if SV_JSON.exists() else {}


class Feature(NamedTuple):
    """One thing to look for in a text."""

    name: str  # "sv.tt.percent"; --only and --skip match its start
    find: Callable[[str], list]  # text -> every hit: (start, end), or (start, end, what to write instead)
    why: str  # one sentence: printed under a mark, and by `rules`
    example: str  # a text in which `find` must hit; the tests hold it to that
    source: str  # where the rule comes from: its primary source, or when and where we found it
    fault: bool = False  # True: by the book, every hit is a fault. False: judged by the data
    tags: tuple = ()  # free labels, each said once in sv.TAGS; --only and --skip match them too


class Mark(NamedTuple):
    """One hit of one feature: the red pen's underline, and whose it is."""

    start: int
    end: int
    text: str  # the words underlined
    feature: Feature
    replacement: str = None  # what to write instead, where the feature can say


class Result(NamedTuple):
    marks: list  # every Mark, in the order of the text
    words: int
    leaning: dict  # {"translated": 3.1}

    @property
    def faults(self):
        return [m for m in self.marks if m.feature.fault]

    @property
    def score(self):
        """Faults for each 1000 words. 0 means no feature judged by the book found anything."""
        return 1000 * len(self.faults) / max(self.words, 1)


# What stands before a hit that opens a sentence: nothing, or a stop, then spaces and quotes.
OPENS = re.compile(r'(?:\A|[.!?\n])[ \t"”»(–-]*\Z')


def rx(pattern, flags=re.IGNORECASE, replace=None):
    """A `find` made of one regex.

    With `replace`, a hit also says what to write instead: a template as for
    `re.sub`, or a function of the match (None from it: nothing to say). Where
    the hit opens a sentence with a capital, so does its replacement.

    >>> rx(r"\\d+ ?%")("upp 25 % i dag")
    [(4, 8)]
    >>> rx(r"(\\d+) ?%", replace=r"\\1 procent")("upp 25 % i dag")
    [(4, 8, '25 procent')]
    >>> rx(r"idag", replace="i dag")("Idag regnar det. Inte idag.")
    [(0, 4, 'I dag'), (22, 26, 'i dag')]
    """
    compiled = re.compile(pattern, flags)

    def find(text):
        hits = []
        for m in compiled.finditer(text):
            new = None if replace is None else replace(m) if callable(replace) else m.expand(replace)
            if new and m.group()[:1].isupper() and OPENS.search(text, max(0, m.start() - 8), m.start()):
                new = new[:1].upper() + new[1:]
            hits.append(m.span() if new in (None, m.group()) else (*m.span(), new))
        return hits

    return find


def features(only=(), skip=()):
    """The features, narrowed by the start of their names or by a tag.

    >>> [f.name for f in features(only=["sv.tt.percent", "sv.tt.c"], skip=["sv.tt.clock"])]
    ['sv.tt.percent']
    >>> [f.name for f in features(only=["advice"])][:2]
    ['sv.tt.e_road_definite', 'sv.tt.lower_tech']
    """
    from .sv import FEATURES  # here, because sv.py takes Feature and rx from this file

    def named(f, words):
        return f.name.startswith(tuple(words)) or not set(words).isdisjoint(f.tags)

    return [f for f in FEATURES if (not only or named(f, only)) and not named(f, skip)]


def rates(feature):
    """For a feature judged by the data: {leaning: [hits for each 1000 words in
    the pile it is held against, the same in the pile the leaning is named after]}.

    >>> rates(features(only=["sv.tt.percent"])[0])       # judged by the book
    {}
    >>> against, toward = rates(features(only=["sv.particle.ju"])[0])["translated"]
    >>> against > toward                                 # native text has more "ju"
    True
    """
    return {name: fit["rates"][feature.name] for name, fit in FITTED.items() if feature.name in fit["rates"]}


def check(text, only=(), skip=()):
    """Run the features over one text.

    >>> r = check("Klockan 18:30 kom ca 1.000 personer.")
    >>> [(m.start, m.end, m.text, m.feature.name) for m in r.marks]
    [(0, 13, 'Klockan 18:30', 'sv.tt.clock'), (18, 20, 'ca', 'sv.tt.abbrev'), (21, 26, '1.000', 'sv.tt.thousands')]
    >>> r.words, len(r.faults), r.score
    (6, 3, 500.0)
    """
    words = len(WORD.findall(text))
    marks, leaning = [], {}
    for f in features(only, skip):
        hits = f.find(text)
        marks += [Mark(a, b, text[a:b], f, *replacement) for a, b, *replacement in hits]
        for name, (against, toward) in rates(f).items():
            # A count with two rates (Poisson): each hit adds the log of their
            # ratio, each word takes back their difference. So a text without
            # a hit leans, a little, away from the pile where hits are common.
            leaning[name] = (
                leaning.get(name, 0.0)
                + len(hits) * math.log(toward / against)
                - words * (toward - against) / 1000
            )
    return Result(sorted(marks, key=lambda m: (m.start, m.end)), words, leaning)


def corrected(text, marks):
    """The text with every replacement made. Where two marks overlap, the first.

    >>> text = "Idag steg priset 25 %, sa hon."
    >>> corrected(text, check(text).marks)
    'I dag steg priset 25 procent, sade hon.'
    """
    out, at = [], 0
    for m in marks:
        if m.replacement is not None and m.start >= at:
            out += [text[at : m.start], m.replacement]
            at = m.end
    return "".join(out) + text[at:]


def rules(only=(), skip=()):
    """Every feature as text: for a reader, or for the context of a model.

    >>> print(rules(only=["sv.tt.percent"]))
    sv.tt.percent: Write out "procent" instead of the sign %.
      e.g. Priset steg 25 % i går.
        -> Priset steg 25 procent i går.
      by the book: TT-språket, Siffror (tt-spraket.tt.se/siffror, read 2026-12-04): "TT använder inte tecknet % och vanligen inte heller förkortningen proc utan skriver ut ordet procent."
    """
    from .sv import TAGS

    out = []
    for f in features(only, skip):
        out += [f"{f.name}: {f.why}", f"  e.g. {f.example}"]
        mended = corrected(f.example, [m for m in check(f.example, only=[f.name]).marks if m.feature is f])
        if mended != f.example:
            out.append(f"    -> {mended}")
        for name, (against, toward) in rates(f).items():
            out.append(
                f"  by the data, hits for each 1000 words: {FITTED[name]['against']} {against:g}, {name} {toward:g}"
            )
        out.append(("  by the book: " if f.fault else "  source: ") + f.source)
        out += [f"  tag {tag}: {TAGS[tag]}" for tag in f.tags]
    return "\n".join(out)


def report(text, result):
    """What `spraklint check FILE` prints: the faults, and the hits that lean
    toward a named pile. Each is line:column, the feature, its verdict and
    tags; the words, and what to write instead where the feature says; why.

    >>> text = "Vi vet det.\\nPriset steg 25 % i går, fick vi veta på E6:an."
    >>> print(report(text, check(text, only=["sv.tt"])))
    2:13 sv.tt.percent  fault
      "25 %" -> "25 procent"
      Write out "procent" instead of the sign %.
    2:41 sv.tt.e_road_definite  fault (advice)
      "E6:an" -> "E6"
      A European road takes no definite form: write "E6", not "E6:an".
    <BLANKLINE>
    2 faults in 13 words, 154 for each 1000
    """
    out = []
    for m in result.marks:
        toward = [f"{name} {math.log(t / a):+.1f}" for name, (a, t) in rates(m.feature).items() if t > a]
        if not (m.feature.fault or toward):
            continue
        line = text.count("\n", 0, m.start) + 1
        column = m.start - text.rfind("\n", 0, m.start)
        verdict = "fault" if m.feature.fault else ", ".join(toward)
        tags = f" ({', '.join(m.feature.tags)})" if m.feature.tags else ""
        instead = "" if m.replacement is None else f' -> "{m.replacement}"'
        out += [f"{line}:{column} {m.feature.name}  {verdict}{tags}", f'  "{m.text}"{instead}', f"  {m.feature.why}"]
    n = len(result.faults)
    out += ["", f"{n} fault{'' if n == 1 else 's'} in {result.words} words, {result.score:.0f} for each 1000"]
    out += [
        f"leans {name} {value:+.1f} (against {FITTED[name]['against']}; 0 is balance)"
        for name, value in result.leaning.items()
    ]
    return "\n".join(out)


def as_json(result):
    """A Result as plain data, for `--json` and for .jsonl files."""
    return {
        "score": round(result.score, 2),
        "words": result.words,
        "leaning": {name: round(value, 3) for name, value in result.leaning.items()},
        "marks": [
            {
                "start": m.start,
                "end": m.end,
                "text": m.text,
                "replacement": m.replacement,
                "feature": m.feature.name,
                "tags": list(m.feature.tags),
                "why": m.feature.why,
                "source": m.feature.source,
                "fault": m.feature.fault,
                "leans": {name: round(math.log(t / a), 3) for name, (a, t) in rates(m.feature).items()},
            }
            for m in result.marks
        ],
    }


def main(argv=None):
    p = argparse.ArgumentParser(prog="spraklint", description=__doc__.split("\n")[0])
    p.add_argument("command", choices=["check", "rules"])
    p.add_argument("files", nargs="*", help='text files, or .jsonl files with a "text" in each line; none reads one text from stdin')
    p.add_argument("--only", action="append", default=[], metavar="NAME", help="only features whose name starts so, or that carry this tag")
    p.add_argument("--skip", action="append", default=[], metavar="NAME", help="no features whose name starts so, or that carry this tag")
    p.add_argument("--json", action="store_true", help="print JSON instead of the report")
    a = p.parse_args(argv)
    if a.command == "rules":
        print(rules(a.only, a.skip))
        return

    def show(text):
        result = check(text, a.only, a.skip)
        print(json.dumps(as_json(result), ensure_ascii=False, indent=2) if a.json else report(text, result))

    if not a.files:
        show(sys.stdin.read())
    for name in a.files:
        with open(name, encoding="utf-8") as f:
            if not name.endswith(".jsonl"):
                show(f.read())
                continue
            for line in f:  # one text a line in, one result a line out
                if line.strip():
                    result = check(json.loads(line)["text"], a.only, a.skip)
                    print(json.dumps(as_json(result), ensure_ascii=False))
