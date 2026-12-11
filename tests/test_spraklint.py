"""Comprehensive test suite for spraklint v2 (Scope 1, Scope 2, Scope 3, Unix CLI, parity)."""
import contextlib
import gzip
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

import spraklint
from spraklint import Linter, check, corrected, features, fix, rules
from spraklint.cli import main as cli_main
from spraklint.lexicon import (
    NOUN_NEU,
    NOUN_OTHER,
    NOUN_UTR,
    OTHER_POS,
    VERB_FIN,
    VERB_INF,
    Lexicon,
)
from spraklint.replace import apply_replace
from spraklint.rules import load_consistency, load_fitted, load_rules, load_tags
from spraklint.score import rule_rates


class EveryRule(unittest.TestCase):
    def test_every_rule_hits_its_own_example(self):
        linter = Linter(books=None, skip_quotes=False, consistency=False, stats=False)
        for r in load_rules():
            with self.subTest(r.name):
                res = linter.check(r.example)
                names = {m.rule.name for m in res.marks}
                self.assertIn(r.name, names)

    def test_names_are_unique(self):
        names = [r.name for r in load_rules()]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 247)

    def test_mutually_exclusive_book_vs_data(self):
        fitted = load_fitted()
        for r in load_rules():
            with self.subTest(r.name):
                self.assertNotEqual(r.fault, bool(rule_rates(r, fitted)))

    def test_all_fitted_rates_belong_to_a_rule(self):
        names = {r.name for r in load_rules()}
        for entry in load_fitted().values():
            self.assertLessEqual(set(entry["rates"]), names)

    def test_tags_are_documented(self):
        tags = load_tags()
        used = {t for r in load_rules() for t in r.tags}
        self.assertLessEqual(used, set(tags))

    def test_not_faults_has_zero_faults_across_all_books(self):
        linter = Linter(books=None, skip_quotes=False, consistency=False, stats=False)
        lines = Path(__file__).with_name("not_faults.txt").read_text(encoding="utf-8").splitlines()
        for line in lines:
            with self.subTest(line):
                self.assertEqual([m.rule.name for m in linter.check(line).faults], [])

    def test_corrected_examples_introduce_no_new_faults(self):
        linter = Linter(books=None, skip_quotes=False, consistency=False, stats=False)
        for r in load_rules():
            marks = linter.check(r.example).marks
            mended = corrected(r.example, marks)
            with self.subTest(r.name):
                left = {m.rule.name for m in linter.check(mended).faults}
                self.assertLessEqual(left, {m.rule.name for m in marks if m.replacement is None})


class EngineExactParity(unittest.TestCase):
    """Verify the single-pass Engine produces 100% identical spans and replacements to naive re.finditer."""

    def test_exact_parity_against_naive_regex_on_522_sentences(self):
        all_rules = load_rules()
        linter = Linter(books=None, skip_quotes=False, consistency=False, stats=False)
        compiled_naive = [
            (
                r,
                re.compile(
                    r.pattern,
                    (re.IGNORECASE if r.ignorecase else 0) | (re.MULTILINE if r.multiline else 0),
                ),
            )
            for r in all_rules
        ]
        texts = [r.example for r in all_rules] + (
            Path(__file__).with_name("not_faults.txt").read_text(encoding="utf-8").splitlines()
        )
        for text in texts:
            fast_res = sorted(
                (m.start, m.end, m.rule.name, m.replacement) for m in linter.check(text).marks
            )
            naive_res = []
            for r, rx in compiled_naive:
                for m in rx.finditer(text):
                    naive_res.append((m.start(), m.end(), r.name, apply_replace(r.replace, m, text)))
            naive_res.sort()
            self.assertEqual(fast_res, naive_res, f"Mismatch on: {text!r}")


class BooksAndReplacements(unittest.TestCase):
    def test_default_book_is_general_swedish_sr(self):
        # TT-only house-style forms are NOT faults by default
        self.assertEqual(check("Idag steg priset 25 % kl 18:30, sa hon.").faults, [])
        # Språkrådet fault IS caught by default
        faults = check("Vi satsar på högre kvalite.").faults
        self.assertEqual([m.rule.name for m in faults], ["sv.sr.kvalitet"])
        self.assertEqual(faults[0].replacement, "kvalitet")

    def test_tt_book_opt_in_and_replacements(self):
        text = "Idag skall vi, dvs. alla, se på TV kl 18:30 osv. Sedan sover vi."
        self.assertEqual(
            fix(text, books=("sr", "tt"), consistency=False),
            "I dag ska vi, det vill säga alla, se på tv kl 18.30 och så vidare. Sedan sover vi.",
        )

    def test_place_names_genitive_s(self):
        text = "Helsinkis borgmästare läser om Vitrysslands historia."
        self.assertEqual(
            fix(text, books=("sr", "tt"), consistency=False),
            "Helsingfors borgmästare läser om Belarus historia.",
        )

    def test_overlapping_and_none_replacements(self):
        res = check("En 25 %-ig ökning kostar 1 kr för NATO:s del.", books=("sr", "tt"))
        self.assertEqual([m.replacement for m in res.faults], [None, None, "Natos"])


class Scope2DocumentLayer(unittest.TestCase):
    def test_quote_masking_skips_quoted_faults_only(self):
        text = 'Han sa: "Det är j-la tråkigt." Det är j-la synd.'
        res_masked = check(text, books=("sr", "tt"), skip_quotes=True, consistency=False)
        res_unmasked = check(text, books=("sr", "tt"), skip_quotes=False, consistency=False)
        masked_swear = [m for m in res_masked.faults if m.rule.name == "sv.tt.swear_abbrev"]
        unmasked_swear = [m for m in res_unmasked.faults if m.rule.name == "sv.tt.swear_abbrev"]
        self.assertEqual(len(masked_swear), 1)
        self.assertEqual(len(unmasked_swear), 2)

    def test_consistency_flags_minority_variant_and_suggests_majority(self):
        text = "I dag regnar det. Vi ses i dag. Idag blir bra."
        res = check(text, books=("sr",), consistency=True)
        cons = [m for m in res.faults if m.rule.book == "consistency"]
        self.assertEqual(len(cons), 1)
        self.assertEqual(cons[0].text, "Idag")
        self.assertEqual(cons[0].replacement, "I dag")
        self.assertEqual(corrected(text, res.marks), "I dag regnar det. Vi ses i dag. I dag blir bra.")

    def test_consistent_text_has_zero_consistency_faults(self):
        self.assertEqual(check("Idag regnar det och idag stannar vi inne.").faults, [])
        self.assertEqual(check("I dag regnar det och i dag stannar vi inne.").faults, [])

    def test_document_stats_lix_ovix_mtld_punct_openers(self):
        text = (
            "Det är viktigt att notera detta – verkligen. "
            "Det är viktigt att se resultaten; eller hur? "
            "Det är viktigt att kontrollera siffrorna!"
        )
        res = check(text)
        st = res.stats
        self.assertEqual(st.sentences, 3)
        self.assertGreater(st.words, 15)
        self.assertGreater(st.lix, 15.0)
        self.assertGreater(st.ovix, 10.0)
        self.assertGreater(st.mtld, 5.0)
        self.assertGreater(st.punct_per_1k["–"], 0.0)
        self.assertEqual(st.repeated_openers, 2)  # "det är viktigt" appears 3 times -> 2 repeats


class Scope3Lexicon(unittest.TestCase):
    def _make_lexicon(self) -> Lexicon:
        return Lexicon(
            words={
                "hon": OTHER_POS,
                "han": OTHER_POS,
                "fick": VERB_FIN,
                "en": OTHER_POS,
                "ett": OTHER_POS,
                "paket": NOUN_NEU,
                "värk": NOUN_UTR,
                "att": OTHER_POS,
                "skriver": VERB_FIN,
                "skriva": VERB_INF,
                "cyklar": VERB_FIN | NOUN_OTHER,  # ambiguous -> must NOT be flagged!
                "bok": NOUN_UTR,
                "bil": NOUN_UTR,
                "verkstad": NOUN_UTR,
                "på": OTHER_POS,
                "gick": VERB_FIN,
                "till": OTHER_POS,
            },
            compounds=frozenset({"bilverkstad"}),
        )

    def test_gender_verb_and_split_compound(self):
        lex = self._make_lexicon()
        linter = Linter(books=("sr",), consistency=False, lexicon=lex)

        res1 = linter.check("Hon fick en paket och ett värk.")
        self.assertEqual(
            [(m.text, m.replacement, m.rule.name) for m in res1.faults],
            [
                ("en paket", "ett paket", "sv.lexicon.gender"),
                ("ett värk", "en värk", "sv.lexicon.gender"),
            ],
        )

        res2 = linter.check("Han försöker att skriver en bok och att cyklar.")
        att_hits = [m for m in res2.faults if m.rule.name == "sv.lexicon.att_finite_verb"]
        self.assertEqual([m.text for m in att_hits], ["att skriver"])  # skips ambiguous "cyklar"!

        res3 = linter.check("Han gick till en bil verkstad.")
        self.assertEqual(
            [(m.text, m.replacement) for m in res3.faults],
            [("bil verkstad", "bilverkstad")],
        )
        self.assertEqual(res3.stats.oov_rate, 0.0)

    def test_lexicon_load_from_gzip_and_oov(self):
        with tempfile.TemporaryDirectory() as d:
            gz = Path(d, "mini.json.gz")
            with gzip.open(gz, "wt", encoding="utf-8") as fh:
                json.dump({"words": {"hej": OTHER_POS}, "compounds": []}, fh)
            linter = Linter(books=("sr",), consistency=False, lexicon=gz)
            res = linter.check("hej blorfxyz")
            self.assertAlmostEqual(res.stats.oov_rate, 0.5)

    def test_bundled_saldo_metadata_precision_and_compounds(self):
        linter = Linter(books=("sr",), consistency=False, lexicon=True)
        self.assertEqual(linter.lexicon.metadata.get("license"), "CC BY 4.0")
        self.assertEqual(linter.lexicon.metadata.get("doi"), "10.23695/agcm-ny22")

        # Productive compounds, Isof Nyordslistan (1986–2025), & lexicon_extra.tsv recognized; typos flagged
        self.assertTrue(linter.lexicon.is_known_word("videosamtal"))
        self.assertTrue(linter.lexicon.is_known_word("söndagsmiddagar"))
        self.assertTrue(linter.lexicon.is_known_word("vibbkodning"))
        self.assertTrue(linter.lexicon.is_known_word("ragebait"))
        self.assertTrue(linter.lexicon.is_known_word("padel"))
        self.assertTrue(linter.lexicon.is_known_word("halloumi"))
        self.assertFalse(linter.lexicon.is_known_word("gympasålen"))

        # Definite & indefinite adjective-noun gender agreement + weekday+time exclusion
        res = linter.check("Vi såg den vita landskapet på måndag morgon. En mekaniskt tangentbord.")
        self.assertEqual(
            [(m.text, m.replacement, m.rule.name) for m in res.faults],
            [
                ("den vita landskapet", "det vita landskapet", "sv.lexicon.gender"),
                ("En mekaniskt tangentbord", "Ett mekaniskt tangentbord", "sv.lexicon.gender"),
            ],
        )

        # Edge-case guards discovered on 47.6M-word corpus:
        # 1) "den på kontoret" (preposition "på" must not trigger adj agreement)
        # 2) "att Ammar" / "att Diar" (capitalized names must not trigger att+finite-verb)
        # 3) "en djur läkare" / "en glas kanna" (lookahead defers gender check to split_compound)
        # 4) "en grupp boende" (2-pass fix merges compound then fixes gender)
        # 5) "kultur kretsar", "konst när" (w2 verb/conjunction must not merge into compound)
        # 6) "ett fartygs kurs", "sin barndoms stad" (genitive -s after determiner)
        # 7) dual-gender/homonym nouns ("ett loppis", "en antihistamin", "ett bygglag", "ett bordtennisracket")
        self.assertEqual(linter.check("Hon lämnade den på kontoret.").faults, [])
        self.assertEqual(linter.check("De vet att Ammar och Diar kommer.").faults, [])
        self.assertEqual(linter.fix("Han besökte en djur läkare med en glas kanna."), "Han besökte en djurläkare med en glaskanna.")
        self.assertEqual(linter.fix("Hon bor på en grupp boende och åt lax med dill sås."), "Hon bor på ett gruppboende och åt lax med dillsås.")
        self.assertEqual(linter.check("Hennes intresse för kultur kretsar kring konst när hon är ledig.").faults, [])
        self.assertEqual(linter.check("Hon kan avgöra om ett fartygs kurs avviker från sin barndoms stad.").faults, [])
        self.assertEqual(linter.check("Hon besökte ett loppis, tog en antihistamin och jobbade i ett bygglag med ett bordtennisracket.").faults, [])

        # Zero false positives across all 275 lines of not_faults.txt
        nf = Path(__file__).with_name("not_faults.txt").read_text(encoding="utf-8").splitlines()
        for line in nf:
            with self.subTest(line):
                lex_hits = [m for m in linter.check(line).faults if m.rule.book == "lexicon"]
                self.assertEqual(lex_hits, [])


class LeaningAndStreaming(unittest.TestCase):
    native = "Det är ju så man gör, tycker jag. Vi ska nämligen rösta ändå."
    translated = "Först av allt, jag skulle vilja peka på det faktum att vi kommer att rösta. Och vi kommer att vinna."

    def test_leaning_direction(self):
        self.assertLess(check(self.native).leaning["translated"], 0)
        self.assertGreater(check(self.translated).leaning["translated"], 0)

    def test_check_iter_serial_and_parallel(self):
        linter = Linter(books=("sr",), stats=True)
        texts = [self.native, self.translated, "Vi vill ha högre kvalite."] * 4
        serial = [r.to_dict() for r in linter.check_iter(texts, workers=1)]
        parallel = [r.to_dict() for r in linter.check_iter(texts, workers=2, chunksize=2)]
        self.assertEqual(serial, parallel)


class UnixCLI(unittest.TestCase):
    def run_cli(self, argv, stdin_text=None):
        out, err = io.StringIO(), io.StringIO()
        old_stdin = sys.stdin
        if stdin_text is not None:
            sys.stdin = io.StringIO(stdin_text)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = cli_main(list(argv))
        finally:
            sys.stdin = old_stdin
        return code, out.getvalue(), err.getvalue()

    def test_check_stdin_exit_codes(self):
        code, out, err = self.run_cli(["check"], stdin_text="En helt ren svensk mening.\n")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("0 faults", out)

        code, out, err = self.run_cli(["check"], stdin_text="Vi kräver bättre kvalite.\n")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("sv.sr.kvalitet", out)

    def test_check_directory_recursive_and_skips_dotfiles(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "ok.txt").write_text("Allt ser bra ut.\n", encoding="utf-8")
            sub = root / "sub"
            sub.mkdir()
            (sub / "bad.md").write_text("Högre kvalite önskas.\n", encoding="utf-8")
            hidden = root / ".git"
            hidden.mkdir()
            (hidden / "ignored.txt").write_text("kvalite\n", encoding="utf-8")

            code, out, err = self.run_cli(["check", str(root)])
            self.assertEqual((code, err), (1, ""))
            self.assertIn("bad.md:1:7 sv.sr.kvalitet", out)
            self.assertNotIn("ignored.txt", out)

    def test_check_jsonl_stdin_streaming(self):
        jsonl = '{"text": "Det kostar 5 %."}\n{"text": "Det kostar fem procent."}\n'
        code, out, err = self.run_cli(["check", "--book", "tt", "--jsonl"], stdin_text=jsonl)
        self.assertEqual((code, err), (1, ""))
        r1, r2 = map(json.loads, out.splitlines())
        self.assertEqual((len(r1["marks"]), r2["score"]), (1, 0))
        self.assertEqual(r1["marks"][0]["replacement"], "5 procent")

    def test_fix_stdin_and_directory_safety(self):
        code, out, err = self.run_cli(["fix", "--book", "tt"], stdin_text="Idag steg priset 25 %.\n")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "I dag steg priset 25 procent.\n")

        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "doc.txt")
            p.write_text("Vi vill ha bättre kvalite.\n", encoding="utf-8")
            # Directory without -i must fail safely with exit code 2
            code, out, err = self.run_cli(["fix", d])
            self.assertEqual(code, 2)
            self.assertIn("--in-place", err)
            # With -i it updates cleanly
            code, out, err = self.run_cli(["fix", d, "-i"])
            self.assertEqual((code, out), (0, ""))
            self.assertEqual(p.read_text(encoding="utf-8"), "Vi vill ha bättre kvalitet.\n")

    def test_rules_and_explain(self):
        code, out, _ = self.run_cli(["rules", "--book", "sr", "--skip", "advice"])
        self.assertEqual(code, 0)
        self.assertIn("sv.sr.i_stort_sett", out)
        self.assertNotIn("sv.sr.kvalitet", out)  # tagged advice -> skipped
        self.assertNotIn("sv.tt.percent", out)   # tt book -> not enabled

        code, out, _ = self.run_cli(["check", "--book", "all", "--explain"])
        self.assertEqual(code, 0)
        self.assertIn("token", out)


import sys  # noqa: E402

if __name__ == "__main__":
    unittest.main()
