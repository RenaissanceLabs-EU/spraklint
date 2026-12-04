"""What spraklint promises. Run: python3 -m unittest"""
import contextlib
import doctest
import io
import json
import tempfile
import unittest
from pathlib import Path

import spraklint
import spraklint.fit
from spraklint import FITTED, check, features, rates


def load_tests(loader, tests, ignore):
    """The examples in the docstrings and in the README are tests too."""
    tests.addTests(doctest.DocTestSuite(spraklint))
    tests.addTests(doctest.DocTestSuite(spraklint.fit))
    tests.addTests(doctest.DocFileSuite("README.md"))
    return tests


class EveryFeature(unittest.TestCase):
    def test_finds_its_own_example(self):
        for f in features():
            with self.subTest(f.name):
                self.assertTrue(f.find(f.example))

    def test_name_is_unique(self):
        names = [f.name for f in features()]
        self.assertEqual(len(names), len(set(names)))

    def test_is_judged_once_by_the_book_or_by_the_data(self):
        for f in features():
            with self.subTest(f.name):
                self.assertNotEqual(f.fault, bool(rates(f)))

    def test_names_where_its_rule_comes_from(self):
        for f in features():
            with self.subTest(f.name):
                self.assertRegex(f.source, r"TT-språket|\(\d{4}\)|Ours, (found in|added to) .* on \d{4}-\d\d-\d\d")

    def test_fitted_rates_belong_to_a_feature(self):
        names = {f.name for f in features()}
        for leaning in FITTED.values():
            self.assertLessEqual(set(leaning["rates"]), names)


class Faults(unittest.TestCase):
    def test_a_fault_names_where_what_why_and_the_book(self):
        (m,) = check("Priset steg 25 % i går.").faults
        self.assertEqual((m.start, m.end, m.text), (12, 16, "25 %"))
        self.assertEqual(m.feature.name, "sv.tt.percent")
        self.assertIn("procent", m.feature.why)
        self.assertIn("TT-språket", m.feature.source)

    def test_score_is_faults_for_each_1000_words(self):
        self.assertEqual(check("Priset steg 25 % i går.").score, 1000 * 1 / 5)

    def test_score_0_means_no_feature_judged_by_the_book_found_anything(self):
        r = check("Priset steg 25 procent i går, klockan 18.30, för 1 609 000 personer.")
        self.assertEqual((r.faults, r.score), ([], 0))

    def test_what_tt_writes_is_not_a_fault(self):
        for fine in ["klockan 18.30", "1 609 000", "3,5 procent", "tiden 3.03.36,52", "bland annat", "5 mm regn"]:
            with self.subTest(fine):
                self.assertEqual(check(fine).faults, [])

    def test_what_only_looks_like_a_fault_is_not_one(self):
        for fine in ["Läs Joh 3:16 i dag.", "Kartan har skala 1:50 000.", "Hon sprang på 2:15,3.",
                     "p-värdet var 0.001 i studien.", "Halten Ca var hög.", "Se /etc/hosts."]:
            with self.subTest(fine):
                self.assertEqual(check(fine).faults, [])


    def test_no_line_of_not_faults_txt_holds_a_fault(self):
        for fine in Path(__file__).with_name("not_faults.txt").read_text(encoding="utf-8").splitlines():
            with self.subTest(fine):
                self.assertEqual([m.feature.name for m in check(fine).faults], [])


class Leaning(unittest.TestCase):
    native = "Det är ju så man gör, tycker jag. Vi ska nämligen rösta ändå."
    translated = "Först av allt, jag skulle vilja peka på det faktum att vi kommer att rösta. Och vi kommer att vinna."

    def test_above_0_leans_toward_the_named_pile_below_0_away(self):
        self.assertLess(check(self.native).leaning["translated"], 0)
        self.assertGreater(check(self.translated).leaning["translated"], 0)

    def test_a_hit_that_leans_is_a_mark_but_not_a_fault(self):
        r = check("Vi beklagar det faktum att ni kom.", only=["sv.calque.faktum"])
        (m,) = r.marks
        self.assertEqual((m.text, m.feature.fault), ("det faktum att", False))
        self.assertEqual((r.faults, r.score), ([], 0))
        self.assertGreater(r.leaning["translated"], 0)

    def test_a_longer_text_of_the_same_kind_leans_further(self):
        self.assertGreater(check(self.translated * 3).leaning["translated"], check(self.translated).leaning["translated"])

    def test_skipped_features_do_not_lean(self):
        self.assertEqual(check(self.translated, only=["sv.tt"]).leaning, {})

    def test_it_tells_the_two_piles_apart_on_text_it_was_not_fitted_on(self):
        self.assertGreater(FITTED["translated"]["heldout"]["auc"], 0.85)


class CommandLine(unittest.TestCase):
    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            spraklint.main(list(argv))
        return out.getvalue()

    def test_check_a_text_file_prints_the_report(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "essay.txt")
            path.write_text("Vi vet det.\nPriset steg 25 % i går.\n", encoding="utf-8")
            out = self.run_main("check", str(path), "--only", "sv.tt")
        self.assertIn('2:13 sv.tt.percent  fault\n  "25 %"', out)
        self.assertIn("1 fault in 8 words", out)

    def test_check_a_jsonl_file_prints_one_result_a_line(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "texts.jsonl")
            path.write_text('{"text": "Det kostar 5 %."}\n{"text": "Det kostar fem procent."}\n', encoding="utf-8")
            first, second = map(json.loads, self.run_main("check", str(path)).splitlines())
        self.assertEqual((len(first["marks"]), second["score"]), (1, 0))

    def test_rules_prints_every_feature(self):
        out = self.run_main("rules")
        for f in features():
            self.assertIn(f.name + ": " + f.why, out)


if __name__ == "__main__":
    unittest.main()
