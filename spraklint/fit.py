"""Fit one leaning: count each data-driven rule in two piles of text and write fitted.json.

    python3 -m spraklint.fit translated native TRAIN.jsonl \\
        --heldout OTHER.jsonl --piles "where the two piles come from"
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterator, Sequence, Tuple

from . import Linter
from .rules import DATA_DIR, load_fitted


def rows(path: str) -> Iterator[Tuple[str, int]]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            assert row["label"] in (0, 1), f"{path}: a label is 0 or 1, not {row['label']!r}"
            yield row["text"], row["label"]


def auc(scores: Sequence[float], labels: Sequence[int]) -> float:
    """The chance that a text with label 1 scores above a text with label 0."""
    order = sorted(range(len(scores)), key=scores.__getitem__)
    rank = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and scores[order[j]] == scores[order[i]]:
            j += 1
        for k in order[i:j]:
            rank[k] = (i + j + 1) / 2
        i = j
    ones = sum(labels)
    return (sum(r for r, y in zip(rank, labels) if y) - ones * (ones + 1) / 2) / (
        ones * (len(labels) - ones)
    )


def count(path: str) -> Tuple[dict, list]:
    """Count data-driven rules across both piles using the single-pass Linter."""
    linter = Linter(books=(), skip_quotes=False, consistency=False, stats=False)
    data_rules = [r for r in linter.active_rules if not r.fault]
    hits = {r.name: [0, 0] for r in data_rules}
    words = [0, 0]
    for text, label in rows(path):
        res = linter.check(text)
        words[label] += res.stats.words
        for m in res.marks:
            if m.rule.name in hits:
                hits[m.rule.name][label] += 1
    rates = {
        name: [float(f"{1000 * (k + 0.5) / w:.3g}") for k, w in zip(ks, words)]
        for name, ks in hits.items()
    }
    return rates, words


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m spraklint.fit", description=__doc__.split("\n")[0])
    p.add_argument("leaning", help="pile where label == 1")
    p.add_argument("against", help="pile where label == 0")
    p.add_argument("train", help=".jsonl to count in")
    p.add_argument("--heldout", help=".jsonl to evaluate held-out AUC")
    p.add_argument("--piles", required=True, help="one-sentence description of the two piles")
    p.add_argument("--out", default=str(DATA_DIR / "fitted.json"), help="output JSON path")
    a = p.parse_args(argv)

    fitted = dict(load_fitted())
    rates, words = count(a.train)
    entry = {"against": a.against, "piles": a.piles, "words": words, "rates": rates}
    fitted[a.leaning] = entry

    print(f"{'hits for each 1000 words':<32}{a.against:>10}{a.leaning:>12}")
    for name, (against, toward) in rates.items():
        print(f"{name:<32}{against:>10g}{toward:>12g}")

    out_path = Path(a.out)
    out_path.write_text(json.dumps(fitted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if a.heldout:
        linter = Linter(books=(), fitted=fitted, skip_quotes=False, consistency=False, stats=False)
        scored = [(linter.check(text).leaning[a.leaning], label) for text, label in rows(a.heldout)]
        entry["heldout"] = {"texts": len(scored), "auc": round(auc(*zip(*scored)), 3)}
        print(f"\nheld out: {entry['heldout']['texts']} texts, AUC {entry['heldout']['auc']}")
        out_path.write_text(json.dumps(fitted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
