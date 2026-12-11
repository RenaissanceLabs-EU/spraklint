"""Migrate the 247 rules and fitted rates from original spraklint into declarative JSON data."""
import json
import re
import sys
from pathlib import Path

SRC_REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent.parent / "spraklint"
DST_DATA = Path(__file__).resolve().parent.parent / "spraklint" / "data"
DST_TESTS = Path(__file__).resolve().parent.parent / "tests"

sys.path.insert(0, str(SRC_REPO))
import spraklint as orig  # noqa: E402
from spraklint import sv as orig_sv  # noqa: E402


# Explicit declarative replacement specs for the 52 callable-replacement rules in original sv.py.
CALLABLE_REPLACEMENTS = {
    "sv.tt.percent": {
        "op": "template",
        "template": r"\1 procent",
        "unless_followed_by": "-",
    },
    "sv.tt.thousands": {"op": "str_replace", "old": ".", "new": " "},
    "sv.tt.abbrev": {
        "op": "map",
        "table": orig_sv.WRITTEN_OUT,
        "lower": True,
        "alpha_only": True,
    },
    "sv.tt.money_abbrev": {
        "op": "map_group",
        "group": 2,
        "table": orig_sv.WRITTEN_OUT,
        "lower": True,
        "template": "{1} {mapped}",
        "unless_group_eq": [1, "1"],
    },
    "sv.tt.i_tiotusentals": {"op": "strip_last", "n": 1},
    "sv.tt.lower_words": {"op": "lower"},
    "sv.tt.lower_medical": {"op": "lower"},
    "sv.tt.lower_tech": {"op": "lower"},
    "sv.tt.lower_covid": {"op": "lower"},
    "sv.tt.word_abbrev_caps": {"op": "capitalize_nocolon"},
    "sv.tt.word_abbrev_colon": {"op": "str_replace", "old": ":", "new": ""},
    "sv.tt.plural_s": {"op": "map_tail_word", "table": orig_sv.PLURAL, "lower": True},
    "sv.tt.ande_plural": {"op": "strip_last", "n": 1},
    "sv.tt.museum_accent": {"op": "str_replace", "old": "é", "new": "e"},
    "sv.tt.synvinkel": {
        "op": "first_group",
        "branches": [[1, "ur{g}"], [2, "från{g}"]],
    },
    "sv.tt.skattereform": {
        "op": "map",
        "table": orig_sv.SKATTEREFORM,
        "lower": True,
        "allow_missing": True,
    },
    "sv.tt.swear_abbrev": {"op": "map", "table": orig_sv.SWEAR, "lower": True},
    "sv.tt.write_apart": {"op": "map", "table": orig_sv.APART, "lower": True},
    "sv.tt.write_together": {"op": "remove_spaces"},
    "sv.tt.letter_abbrev_caps": {"op": "lower_first"},
    "sv.tt.ubat": {"op": "str_replace", "old": "-", "new": "", "lower": True},
    "sv.tt.government_caps": {"op": "lower_first"},
    "sv.tt.intercaps": {
        "op": "map",
        "table": orig_sv.NORMALISED,
        "lower": False,
        "allow_missing": True,
    },
    "sv.tt.title_caps": {"op": "lower_first"},
    "sv.tt.von_caps": {"op": "lower_first"},
    "sv.tt.hissa_halv_stang": {
        "op": "map_group",
        "group": 1,
        "table": {
            "": "sänka",
            "r": "sänker",
            "de": "sänkte",
            "s": "sänks",
            "t": "sänkt",
            "des": "sänktes",
        },
        "lower": True,
        "template": "{mapped}{2}",
    },
    "sv.tt.stangda_dorrar": {
        "op": "if_any_group",
        "groups": [1, 2],
        "then": "bakom stängda dörrar",
        "else": "stängda dörrar",
    },
    "sv.tt.ju_ju": {"op": "sub", "pattern": r"ju(\s+\S+)$", "repl": r"desto\1"},
    "sv.tt.omkom_efter": {
        "op": "map_group",
        "group": 1,
        "table": {"": "avled", "mer": "avlider", "mit": "avlidit"},
        "lower": True,
        "template": "{mapped}{2}",
    },
    "sv.tt.tungt_bevapnad": {"op": "sub", "pattern": r"(?i)tungt", "repl": "kraftigt"},
    "sv.tt.decimal_singular": {
        "op": "map_group",
        "group": 2,
        "table": orig_sv.UNIT_PLURAL,
        "lower": True,
        "template": "{1} {mapped}",
    },
    "sv.tt.unit_digits": {
        "op": "map_group",
        "group": 1,
        "table": orig_sv.DIGITS,
        "lower": True,
        "template": "{mapped} {2}",
    },
    "sv.tt.abbrev_points": {"op": "str_replace", "old": ".", "new": ""},
    "sv.tt.abbrev_definite_colon": {"op": "join_groups", "sep": ":"},
    "sv.tt.party_caps": {"op": "upper_group", "group": 2, "template": "{1}({upper})"},
    "sv.tt.place_names": {
        "op": "map_genitive",
        "group": 1,
        "genitive_group": 2,
        "table": orig_sv.PLACES,
    },
    "sv.tt.kings": {
        "op": "map",
        "table": {"Gustaf": "Gustav", "Carl": "Karl"},
        "lower": False,
    },
    "sv.tt.magnetrontgen": {
        "op": "map",
        "table": {"magnetröntgen": "undersökning med magnetkamera"},
        "lower": True,
        "allow_missing": True,
    },
    "sv.tt.kind_letter_caps": {"op": "upper_first"},
    "sv.tt.virus_lower": {"op": "lower"},
    "sv.tt.old_country_names": {
        "op": "map_genitive",
        "group": 1,
        "genitive_group": 2,
        "table": orig_sv.PLACES,
    },
    "sv.tt.stoppa_fran": {
        "op": "sub_group",
        "group": 1,
        "pattern": r"(?i)^stopp",
        "repl": "hindr",
        "template": "{subbed}{2}",
    },
    "sv.sr.medans": {
        "op": "prefix_branch",
        "chars": "mM",
        "then": "medan",
        "else": "förrän",
    },
    "sv.sr.aven_fast": {
        "op": "prefix_branch",
        "chars": "äÄ",
        "then": "fastän",
        "else": "trots att",
    },
    "sv.sr.kvalitet": {
        "op": "map_group",
        "group": 1,
        "table": {"n": "en", "ns": "ens"},
        "lower": False,
        "passthrough": True,
        "template": "kvalitet{mapped}",
    },
    "sv.sr.weekday_caps": {"op": "lower_first"},
    "sv.sr.month_caps": {"op": "lower_first"},
    "sv.sr.greeting_caps": {"op": "lower"},
    "sv.sr.holiday_caps": {"op": "lower_first"},
    "sv.sr.four_points": {
        "op": "prefix_branch",
        "chars": "…",
        "then": "…",
        "else": "...",
    },
    "sv.sr.double_comparison": {
        "op": "first_group",
        "branches": [[1, "{g}"], [2, "{g}"]],
    },
    "sv.sr.bade_men_ocksa": {
        "op": "sub",
        "pattern": r",?\s+men\s+(?:också|även)$",
        "repl": " och",
    },
}

# Rules that should be skipped inside verbatim quotes when skip_quotes=True.
QUOTE_SENSITIVE_RULES = {
    "sv.tt.sa",
    "sv.tt.dom",
    "sv.tt.skattereform",
    "sv.tt.swear_abbrev",
    "sv.tt.fick_sparken",
    "sv.sr.medans",
}


def main():
    DST_DATA.mkdir(parents=True, exist_ok=True)
    DST_TESTS.mkdir(parents=True, exist_ok=True)

    buckets = {"sr": [], "tt": [], "data": []}
    for f in orig_sv.FEATURES:
        cells = {
            v: c.cell_contents
            for v, c in zip(f.find.__code__.co_freevars, f.find.__closure__)
        }
        compiled = cells["compiled"]
        rep = cells["replace"]

        if rep is None:
            rep_spec = None
        elif isinstance(rep, str):
            rep_spec = rep
        else:
            assert f.name in CALLABLE_REPLACEMENTS, f"Missing replacement spec for {f.name}"
            rep_spec = CALLABLE_REPLACEMENTS[f.name]

        if f.name.startswith("sv.sr."):
            book = "sr"
        elif f.name.startswith("sv.tt."):
            book = "tt"
        else:
            book = None

        tags = list(f.tags)
        if f.name in QUOTE_SENSITIVE_RULES and "skip_in_quotes" not in tags:
            tags.append("skip_in_quotes")

        entry = {
            "name": f.name,
            "book": book,
            "pattern": compiled.pattern,
            "ignorecase": bool(compiled.flags & re.IGNORECASE),
            "multiline": bool(compiled.flags & re.MULTILINE),
            "replace": rep_spec,
            "why": f.why,
            "example": f.example,
            "source": f.source,
            "fault": f.fault,
            "tags": tags,
        }
        buckets[book or "data"].append(entry)

    for key, filename in [("sr", "sv_sr.json"), ("tt", "sv_tt.json"), ("data", "sv_data.json")]:
        path = DST_DATA / filename
        path.write_text(
            json.dumps(buckets[key], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {len(buckets[key]):>3} rules -> {path.name}")

    tags = dict(orig_sv.TAGS)
    tags["skip_in_quotes"] = (
        "Often legitimate inside verbatim direct quotes; ignored when quote-masking is enabled."
    )
    (DST_DATA / "tags.json").write_text(
        json.dumps(tags, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Copy fitted rates
    fitted = json.loads((SRC_REPO / "spraklint" / "sv.json").read_text(encoding="utf-8"))
    (DST_DATA / "fitted.json").write_text(
        json.dumps(fitted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Scope 2: Document-level consistency pairs (variants where Språkrådet says both are fine if consistent)
    consistency = [
        {
            "name": "sv.consistency.idag",
            "variants": [
                {"label": "idag", "tokens": ["idag"]},
                {"label": "i dag", "tokens": ["i", "dag"]},
            ],
            "why": 'Mixes "idag" and "i dag" in the same text; pick one form and stay consistent.',
            "example": "Idag regnar det, men i dag ska vi ändå gå ut.",
            "source": "Språkrådet, Frågelådan (frageladan.isof.se/faqs/23289, read 2026-12-04): both forms are accepted if used consistently.",
            "fault": True,
            "tags": ["advice", "skip_in_quotes"],
        },
        {
            "name": "sv.consistency.istallet",
            "variants": [
                {"label": "istället", "tokens": ["istället"]},
                {"label": "i stället", "tokens": ["i", "stället"]},
            ],
            "why": 'Mixes "istället" and "i stället" in the same text; stay consistent.',
            "example": "Vi gick istället dit, och i stället blev det lugnt.",
            "source": "Språkrådet, Frågelådan (frageladan.isof.se/faqs/18357, read 2026-12-04): both forms are accepted if used consistently.",
            "fault": True,
            "tags": ["advice", "skip_in_quotes"],
        },
        {
            "name": "sv.consistency.sa_sade",
            "variants": [
                {"label": "sa", "tokens": ["sa"]},
                {"label": "sade", "tokens": ["sade"]},
            ],
            "why": 'Mixes "sa" and "sade" in the same text; pick one form and stay consistent.',
            "example": "Hon sa ja först, men sedan sade hon nej.",
            "source": "Språkrådet, Frågelådan (frageladan.isof.se/faqs/24441, read 2026-12-04): both \"sa\" and \"sade\" are accepted in writing; stay consistent.",
            "fault": True,
            "tags": ["advice", "skip_in_quotes"],
        },
        {
            "name": "sv.consistency.ska_skall",
            "variants": [
                {"label": "ska", "tokens": ["ska"]},
                {"label": "skall", "tokens": ["skall"]},
            ],
            "why": 'Mixes "ska" and "skall" in the same text; stay consistent.',
            "example": "Vi ska börja nu och skall vara klara i kväll.",
            "source": "Språkrådet / Snabba skrivregler: both \"ska\" and \"skall\" are accepted if used consistently.",
            "fault": True,
            "tags": ["advice", "skip_in_quotes"],
        },
        {
            "name": "sv.consistency.framforallt",
            "variants": [
                {"label": "framförallt", "tokens": ["framförallt"]},
                {"label": "framför allt", "tokens": ["framför", "allt"]},
            ],
            "why": 'Mixes "framförallt" and "framför allt" in the same text; stay consistent.',
            "example": "Det gäller framförallt barn, men framför allt äldre.",
            "source": "Språkrådet, Frågelådan (frageladan.isof.se/faqs/23289, read 2026-12-04): both forms are accepted if used consistently.",
            "fault": True,
            "tags": ["advice", "skip_in_quotes"],
        },
    ]
    (DST_DATA / "consistency.json").write_text(
        json.dumps(consistency, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Copy not_faults.txt and LICENSE
    (DST_TESTS / "not_faults.txt").write_text(
        (SRC_REPO / "not_faults.txt").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (DST_DATA.parent.parent / "LICENSE").write_text(
        (SRC_REPO / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8"
    )
    print("Migration complete.")


if __name__ == "__main__":
    main()
