from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

import _pathfix  # noqa: F401

from growthscore_reports.claims import ProhibitedClaimError
from growthscore_reports.language import (
    LanguagePackError,
    language_pack_from_dict,
    load_language_pack,
)
from growthscore_reports.models import CANONICAL_GAP_CODES

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
APPROVED_LANGUAGE_PATH = REPO_ROOT / "business" / "report-language-approved.json"


def _approved_dict():
    return json.loads(APPROVED_LANGUAGE_PATH.read_text(encoding="utf-8"))


class LanguagePackTests(unittest.TestCase):
    def test_loads_real_approved_language_pack(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        self.assertEqual(pack.status, "approved")
        self.assertTrue(pack.has_gap("NO_OWNED_WEBSITE"))

    def test_only_one_runtime_language_source_is_referenced(self):
        # The lane's own draft report-language.json is retired; it must not
        # exist anywhere in the merged tree.
        self.assertFalse((REPO_ROOT / "business" / "report-language.json").exists())

    def test_covers_every_canonical_gap_code(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        self.assertEqual(set(pack.gaps.keys()), CANONICAL_GAP_CODES)

    def test_every_gap_has_four_required_fields(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        for code in CANONICAL_GAP_CODES:
            gap_language = pack.gap(code)
            self.assertTrue(gap_language.why_it_matters)
            self.assertTrue(gap_language.what_a_fix_could_affect)
            self.assertTrue(gap_language.limit)
            self.assertTrue(gap_language.next_step)

    def test_missing_required_report_key_rejected(self):
        data = _approved_dict()
        del data["report"]["footer"]
        with self.assertRaises(LanguagePackError):
            language_pack_from_dict(data, source="test")

    def test_missing_canonical_gap_code_rejected(self):
        data = _approved_dict()
        del data["gaps"]["NO_OWNED_WEBSITE"]
        with self.assertRaises(LanguagePackError):
            language_pack_from_dict(data, source="test")

    def test_gap_missing_required_field_rejected(self):
        data = _approved_dict()
        del data["gaps"]["NO_OWNED_WEBSITE"]["limit"]
        with self.assertRaises(LanguagePackError):
            language_pack_from_dict(data, source="test")

    def test_missing_publication_rules_key_rejected(self):
        data = _approved_dict()
        del data["publication_rules"]["minimum_evidence_coverage"]
        with self.assertRaises(LanguagePackError):
            language_pack_from_dict(data, source="test")

    def test_prohibited_claim_in_report_text_rejected(self):
        data = _approved_dict()
        data["report"]["closing"] = "We guarantee $500 more in revenue."
        with self.assertRaises(ProhibitedClaimError):
            language_pack_from_dict(data, source="test")

    def test_prohibited_claim_in_gap_text_rejected(self):
        data = _approved_dict()
        data["gaps"]["NO_OWNED_WEBSITE"]["why_it_matters"] = "This will guarantee more revenue you are losing."
        with self.assertRaises(ProhibitedClaimError):
            language_pack_from_dict(data, source="test")

    def test_render_report_text_substitutes_placeholders(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        rendered = pack.render_report_text("title", display_name="Example Shop", growth_score=41)
        self.assertEqual(rendered, "Example Shop Growth Score: 41/100")

    def test_report_text_unknown_key_raises(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        with self.assertRaises(LanguagePackError):
            pack.report_text("does_not_exist")

    def test_gap_unknown_code_raises(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        with self.assertRaises(LanguagePackError):
            pack.gap("NOT_A_REAL_CODE")

    def test_has_gap_returns_false_for_unknown_code(self):
        pack = load_language_pack(APPROVED_LANGUAGE_PATH)
        self.assertFalse(pack.has_gap("NOT_A_REAL_CODE"))

    def test_pack_dict_is_not_mutated_by_validation(self):
        data = _approved_dict()
        snapshot = copy.deepcopy(data)
        language_pack_from_dict(data, source="test")
        self.assertEqual(data, snapshot)


if __name__ == "__main__":
    unittest.main()
