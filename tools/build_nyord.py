"""Compile Isof / Språkbanken's `isof-nyord.jsonl` (1986–2025, CC BY 4.0) into `spraklint/data/nyord.tsv`.

Source:
  Nyord (`isof-nyord.jsonl`), Institutet för språk och folkminnen (Isof) / Språkrådet,
  distributed by Språkbanken Text, University of Gothenburg.
  License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
  DOI: https://doi.org/10.23695/dqdn-zq31
  Resource: https://spraakbanken.gu.se/resurser/nyord
  Download: https://sprakbanken.se/nedladdningar/karp/isof-nyord.jsonl

Usage:
  python3 tools/build_nyord.py data_local/isof-nyord.jsonl --out spraklint/data/nyord.tsv
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path


def build_nyord_tsv(jsonl_path: Path, out_path: Path) -> int:
    with jsonl_path.open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    years = sorted({str(r.get("List/bokår", "")).strip() for r in rows if r.get("List/bokår")})
    year_span = f"{years[0]}–{years[-1]}" if years else ""

    # Map UPOS -> conservative spraklint lexicon tags (never guessing noun gender)
    by_word = {}
    for r in rows:
        raw = str(r.get("Ord", "")).strip().lower()
        # Handle comma/slash variants if any, otherwise single clean words
        if not raw or " " in raw or "-" in raw or not raw.isalpha():
            continue
        upos = str(r.get("upos", "")).upper()
        tags = by_word.setdefault(raw, set())
        if upos == "NOUN":
            tags.add("no")
            if len(raw) >= 7:
                tags.add("cmp")
        elif upos == "VERB":
            tags.add("vi")
        elif upos == "ADJ":
            tags.add("ao")
        else:
            tags.add("o")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        fh.write(f"# name: Nyordslistan / Isof Nyord ({year_span})\n")
        fh.write("# source: Institutet för språk och folkminnen (Isof) / Språkrådet, via Språkbanken Text\n")
        fh.write("# license: CC BY 4.0\n")
        fh.write("# license_url: https://creativecommons.org/licenses/by/4.0/\n")
        fh.write("# doi: 10.23695/dqdn-zq31\n")
        fh.write("# resource_url: https://spraakbanken.gu.se/resurser/nyord\n")
        fh.write("# download_url: https://sprakbanken.se/nedladdningar/karp/isof-nyord.jsonl\n")
        fh.write(f"# source_entries: {len(rows)}\n")
        fh.write(f"# built_on: {datetime.date.today().isoformat()}\n")
        fh.write("# format: word<TAB>tags  (no=noun_other, vi=verb_inf, ao=adj_other, o=other_pos, cmp=compound)\n")
        for w in sorted(by_word):
            fh.write(f"{w}\t{','.join(sorted(by_word[w]))}\n")

    return len(by_word)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("nyord_jsonl", help="Path to isof-nyord.jsonl downloaded from Språkbanken")
    p.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "spraklint" / "data" / "nyord.tsv"),
        help="Output .tsv path",
    )
    a = p.parse_args()
    n = build_nyord_tsv(Path(a.nyord_jsonl), Path(a.out))
    print(f"Wrote {n:,} single-word Nyordslistan entries -> {a.out}")


if __name__ == "__main__":
    main()
