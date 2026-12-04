"""Fit one leaning: count each feature in two piles of text and write the rates.

    python3 -m spraklint.fit translated native TRAIN.jsonl \\
        --heldout OTHER.jsonl --piles "where the two piles come from"

Each line of a file is JSON with a "text" and a "label": 1 for the pile the
leaning is named after, 0 for the pile it is held against. A feature judged by
the book is not fitted: the book has judged it already.
"""
import argparse
import json

from . import FITTED, SV_JSON, WORD, check, features


def rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            assert row["label"] in (0, 1), f"{path}: a label is 0 or 1, not {row['label']!r}"
            yield row["text"], row["label"]


def count(path):
    """({feature: [rate where the label is 0, rate where it is 1]}, the words
    of each pile). A rate is hits for each 1000 words. Half a hit is added to
    each count, so that a feature never seen in a pile keeps a rate above 0.
    """
    feats = [f for f in features() if not f.fault]
    hits = {f.name: [0, 0] for f in feats}
    words = [0, 0]
    for text, label in rows(path):
        words[label] += len(WORD.findall(text))
        for f in feats:
            hits[f.name][label] += len(f.find(text))
    return {n: [float(f"{1000 * (k + 0.5) / w:.3g}") for k, w in zip(ks, words)] for n, ks in hits.items()}, words


def auc(scores, labels):
    """The chance that a text with label 1 scores above a text with label 0.

    >>> auc([0.1, 0.4, 0.35, 0.8], [0, 0, 1, 1])
    0.75
    """
    order = sorted(range(len(scores)), key=scores.__getitem__)
    rank = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and scores[order[j]] == scores[order[i]]:
            j += 1
        for k in order[i:j]:
            rank[k] = (i + j + 1) / 2  # tied scores share the mean of their ranks
        i = j
    ones = sum(labels)
    return (sum(r for r, y in zip(rank, labels) if y) - ones * (ones + 1) / 2) / (ones * (len(labels) - ones))


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m spraklint.fit", description=__doc__.split("\n")[0])
    p.add_argument("leaning", help="the pile where the label is 1; it names the leaning")
    p.add_argument("against", help="the pile where the label is 0")
    p.add_argument("train", help=".jsonl to count in")
    p.add_argument("--heldout", help=".jsonl that was not counted in: how well does the leaning tell its piles apart there")
    p.add_argument("--piles", required=True, help="where the two piles come from, in a sentence")
    a = p.parse_args(argv)

    fit, words = count(a.train)
    FITTED[a.leaning] = entry = {"against": a.against, "piles": a.piles, "words": words, "rates": fit}
    print(f"{'hits for each 1000 words':<28}{a.against:>10}{a.leaning:>12}")
    for name, (against, toward) in fit.items():
        print(f"{name:<28}{against:>10g}{toward:>12g}")
    if a.heldout:  # `check` reads FITTED, so it leans by the rates just counted
        scored = [(check(text).leaning[a.leaning], label) for text, label in rows(a.heldout)]
        entry["heldout"] = {"texts": len(scored), "auc": round(auc(*zip(*scored)), 3)}
        print(f"\nheld out: {entry['heldout']['texts']} texts, AUC {entry['heldout']['auc']}")
    SV_JSON.write_text(json.dumps(FITTED, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
