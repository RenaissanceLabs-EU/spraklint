"""Compile Språkbanken's saldom.xml (CC BY 4.0) into human-readable `spraklint/data/saldo.tsv`.

Source:
  SALDO's morphology (`saldom.xml`), Språkbanken Text, University of Gothenburg
  License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
  DOI: https://doi.org/10.23695/agcm-ny22
  Download: https://svn.spraakbanken.gu.se/sb-arkiv/pub/lmf/saldom/saldom.xml

Usage:
  python3 tools/build_saldo.py data_local/saldom.xml --out spraklint/data/saldo.tsv
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from spraklint.lexicon import (  # noqa: E402
    ADJ_NEU,
    ADJ_OTHER,
    ADJ_UTR,
    FLAG_TAGS,
    NOUN_DEF_N,
    NOUN_NEU,
    NOUN_OTHER,
    NOUN_UTR,
    OTHER_POS,
    VERB_FIN,
    VERB_INF,
    VERB_OTHER,
)

# Bound compound-stem MSD tags (not standalone Swedish words)
_STEM_MSDS = frozenset({"ci", "cm", "sms", "c"})


def parse_saldom(xml_path: Path):
    """Stream-parse saldom.xml (LMF) into standalone word bitmasks, closed compounds, and `ci` stems."""
    words = {}
    compounds = set()
    ci_stems = set()
    entries = 0

    for _event, elem in ET.iterparse(str(xml_path), events=("end",)):
        if elem.tag != "LexicalEntry":
            continue
        entries += 1
        pos = ""
        inherent_gender = ""

        lemma = elem.find("Lemma")
        form_rep = lemma.find("FormRepresentation") if lemma is not None else None
        if form_rep is not None:
            for feat in form_rep.findall("feat"):
                att = feat.attrib.get("att")
                val = feat.attrib.get("val", "")
                if att == "partOfSpeech":
                    pos = val
                elif att == "inherent":
                    inherent_gender = val

        for wf in elem.findall("WordForm"):
            written = ""
            msd = ""
            for feat in wf.findall("feat"):
                att = feat.attrib.get("att")
                val = feat.attrib.get("val", "")
                if att == "writtenForm":
                    written = val.lower()
                elif att == "msd":
                    msd = val
            if not written or " " in written or not any(c.isalpha() for c in written):
                continue

            # Keep compound-initial stems separately for productive compound decomposition
            if msd in _STEM_MSDS:
                if msd in ("ci", "c") and len(written) >= 3 and written.isalpha():
                    ci_stems.add(written)
                continue

            if "-" in written:
                continue

            bit = 0
            if pos == "nn":
                if "sg indef nom" in msd:
                    if inherent_gender == "u":
                        bit = NOUN_UTR
                    elif inherent_gender == "n":
                        bit = NOUN_NEU
                    else:
                        bit = NOUN_OTHER
                elif "sg def nom" in msd and inherent_gender == "n":
                    bit = NOUN_DEF_N
                else:
                    bit = NOUN_OTHER
                if len(written) >= 7 and written.isalpha() and "gen" not in msd:
                    compounds.add(written)
            elif pos == "vb":
                if msd.startswith("inf"):
                    bit = VERB_INF
                elif "pres ind" in msd or "pret ind" in msd:
                    bit = VERB_FIN
                else:
                    bit = VERB_OTHER
            elif pos == "av":
                if msd == "pos indef sg u nom":
                    bit = ADJ_UTR
                elif msd == "pos indef sg n nom":
                    bit = ADJ_NEU
                else:
                    bit = ADJ_OTHER
            else:
                bit = OTHER_POS

            words[written] = words.get(written, 0) | bit

        elem.clear()

    metadata = {
        "name": "SALDO's morphology (compiled derivative table)",
        "source": "Språkbanken Text, University of Gothenburg",
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "doi": "10.23695/agcm-ny22",
        "resource_url": "https://spraakbanken.gu.se/en/resources/saldom",
        "download_url": "https://svn.spraakbanken.gu.se/sb-arkiv/pub/lmf/saldom/saldom.xml",
        "lexical_entries": str(entries),
        "built_on": datetime.date.today().isoformat(),
    }
    return words, compounds, ci_stems, metadata


def write_tsv(out: Path, words: dict, compounds: set, ci_stems: set, metadata: dict) -> int:
    all_keys = sorted(set(words) | compounds | ci_stems)
    with out.open("w", encoding="utf-8") as fh:
        for k, v in metadata.items():
            fh.write(f"# {k}: {v}\n")
        fh.write(
            "# format: word<TAB>tags  "
            "(nu=noun_u, nn=noun_n, ndn=noun_def_n, no=noun_other, "
            "vi=verb_inf, vf=verb_fin, vo=verb_other, "
            "au=adj_u, an=adj_n, ao=adj_other, o=other_pos, cmp=compound, ci=compound_initial)\n"
        )
        for w in all_keys:
            b = words.get(w, 0)
            tags = [name for bit, name in FLAG_TAGS if b & bit]
            if w in compounds:
                tags.append("cmp")
            if w in ci_stems:
                tags.append("ci")
            fh.write(f"{w}\t{','.join(tags)}\n")
    return len(all_keys)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("saldom_xml", help="Path to saldom.xml downloaded from Språkbanken")
    p.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "spraklint" / "data" / "saldo.tsv"),
        help="Output .tsv, .json, or .json.gz path",
    )
    a = p.parse_args()

    words, compounds, ci_stems, metadata = parse_saldom(Path(a.saldom_xml))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.suffix == ".tsv":
        n_rows = write_tsv(out, words, compounds, ci_stems, metadata)
        print(
            f"Wrote {n_rows:,} rows ({len(words):,} words, {len(compounds):,} compounds, "
            f"{len(ci_stems):,} ci stems) -> {out}"
        )
    else:
        payload = {
            "metadata": metadata,
            "words": words,
            "compounds": sorted(compounds),
            "ci": sorted(ci_stems),
        }
        if out.suffix == ".gz":
            with gzip.open(out, "wt", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        else:
            out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"Wrote {len(words):,} words -> {out}")


if __name__ == "__main__":
    main()
