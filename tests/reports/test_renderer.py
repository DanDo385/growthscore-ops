from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import _pathfix  # noqa: F401

from growthscore_reports.language import load_language_pack
from growthscore_reports.models import ProspectReportSnapshot
from growthscore_reports.renderer import (
    ReportRefused,
    build_output_basename,
    evaluate_publication_gate,
    render_report,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
LANGUAGE_PATH = REPO_ROOT / "business" / "report-language-approved.json"
VALID_FIXTURE = REPO_ROOT / "fixtures" / "reports" / "sample_prospect_report.json"
INVALID_FIXTURE = REPO_ROOT / "fixtures" / "reports" / "sample_prospect_report_invalid.json"


def _load_snapshot(path: Path) -> ProspectReportSnapshot:
    return ProspectReportSnapshot.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _valid_snapshot_dict(**overrides):
    base = json.loads(VALID_FIXTURE.read_text(encoding="utf-8"))
    base.update(overrides)
    return base


class PublicationGateTests(unittest.TestCase):
    def setUp(self):
        self.language = load_language_pack(LANGUAGE_PATH)

    def test_valid_fixture_passes_gate(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        self.assertEqual(evaluate_publication_gate(snapshot, self.language), [])

    def test_null_score_refused(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(growth_score=None))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "SCORE_NULL" for f in failures))

    def test_publication_ineligible_refused(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(publication_eligible=False))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "PUBLICATION_INELIGIBLE" for f in failures))

    def test_unverified_website_status_refused(self):
        for status in ("unknown", "partial", "stale", "not_applicable"):
            with self.subTest(status=status):
                snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(website_status=status))
                failures = evaluate_publication_gate(snapshot, self.language)
                self.assertTrue(any(f.code == "WEBSITE_STATUS_UNVERIFIED" for f in failures))

    def test_verified_false_website_status_allowed(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(website_status="verified_false"))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertFalse(any(f.code == "WEBSITE_STATUS_UNVERIFIED" for f in failures))

    def test_low_coverage_refused(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(evidence_coverage=0.5))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "EVIDENCE_COVERAGE_BELOW_MINIMUM" for f in failures))

    def test_null_coverage_refused(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(evidence_coverage=None))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "EVIDENCE_COVERAGE_BELOW_MINIMUM" for f in failures))

    def test_coverage_exactly_at_minimum_passes(self):
        snapshot = ProspectReportSnapshot.from_dict(_valid_snapshot_dict(evidence_coverage=0.70))
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertFalse(any(f.code == "EVIDENCE_COVERAGE_BELOW_MINIMUM" for f in failures))

    def test_gap_without_evidence_refused(self):
        data = _valid_snapshot_dict()
        data["gaps"][0]["evidence"] = []
        snapshot = ProspectReportSnapshot.from_dict(data)
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "GAP_WITHOUT_EVIDENCE" for f in failures))

    def test_gap_code_missing_from_language_pack_refused(self):
        # A gap code is always validated against the canonical set at parse
        # time, and the approved pack always carries all canonical codes, so
        # this can only happen if a LanguagePack is hand-built (bypassing
        # load_language_pack/language_pack_from_dict validation) and is
        # missing an entry. Defense-in-depth check at gate time.
        snapshot = _load_snapshot(VALID_FIXTURE)
        broken_language = replace(self.language, gaps={})
        failures = evaluate_publication_gate(snapshot, broken_language)
        self.assertTrue(any(f.code == "UNKNOWN_LANGUAGE_KEY" for f in failures))

    def test_unknown_presented_as_absent_refused(self):
        data = _valid_snapshot_dict(
            gaps=[
                {
                    "code": "NO_OWNED_WEBSITE",
                    "observed_fact": "No owned domain was found.",
                    "evidence": [{"evidence_id": "ev-1"}],
                }
            ],
            unknowns=[{"field_name": "owned_website", "note": "unresolved"}],
        )
        snapshot = ProspectReportSnapshot.from_dict(data)
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "UNKNOWN_PRESENTED_AS_ABSENT" for f in failures))

    def test_prohibited_claim_in_observed_fact_refused(self):
        data = _valid_snapshot_dict()
        data["gaps"][0]["observed_fact"] = "This gap is costing you $500 in revenue you are losing."
        snapshot = ProspectReportSnapshot.from_dict(data)
        failures = evaluate_publication_gate(snapshot, self.language)
        self.assertTrue(any(f.code == "PROHIBITED_CLAIM_CONTENT" for f in failures))

    def test_invalid_fixture_has_multiple_failures(self):
        snapshot = _load_snapshot(INVALID_FIXTURE)
        failures = evaluate_publication_gate(snapshot, self.language)
        codes = {f.code for f in failures}
        self.assertIn("WEBSITE_STATUS_UNVERIFIED", codes)
        self.assertIn("EVIDENCE_COVERAGE_BELOW_MINIMUM", codes)
        self.assertIn("GAP_WITHOUT_EVIDENCE", codes)
        self.assertIn("UNKNOWN_PRESENTED_AS_ABSENT", codes)


class RenderReportTests(unittest.TestCase):
    def setUp(self):
        self.language = load_language_pack(LANGUAGE_PATH)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.output_dir = Path(self._tmp.name)

    def test_valid_fixture_renders_html_and_json(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        result = render_report(snapshot, self.language, self.output_dir)
        self.assertTrue(result.html_path.exists())
        self.assertTrue(result.json_path.exists())
        self.assertEqual(result.html_path.name, "prospect-0001_scan-0001.html")

    def test_refused_snapshot_raises_and_writes_no_files(self):
        snapshot = _load_snapshot(INVALID_FIXTURE)
        with self.assertRaises(ReportRefused) as ctx:
            render_report(snapshot, self.language, self.output_dir)
        self.assertGreaterEqual(len(ctx.exception.failures), 1)
        self.assertEqual(list(self.output_dir.iterdir()), [])

    def test_deterministic_output(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        out_a = self.output_dir / "a"
        out_b = self.output_dir / "b"
        result_a = render_report(snapshot, self.language, out_a)
        result_b = render_report(snapshot, self.language, out_b)
        self.assertEqual(result_a.html, result_b.html)
        self.assertEqual(result_a.snapshot_json, result_b.snapshot_json)

    def test_html_escapes_hostile_observed_fact(self):
        data = _valid_snapshot_dict()
        data["gaps"][0]["observed_fact"] = '<script>alert("x")</script> & "quoted"'
        snapshot = ProspectReportSnapshot.from_dict(data)
        result = render_report(snapshot, self.language, self.output_dir)
        self.assertNotIn("<script>alert", result.html)
        self.assertIn("&lt;script&gt;", result.html)

    def test_safe_filename_uses_only_ids(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        basename = build_output_basename(snapshot)
        self.assertEqual(basename, f"{snapshot.prospect_id}_{snapshot.scan_id}")
        self.assertNotRegex(basename, r"[^A-Za-z0-9_-]")

    def test_fixture_html_smoke_assertions(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        result = render_report(snapshot, self.language, self.output_dir)
        html = result.html
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn(str(snapshot.growth_score), html)
        self.assertIn(snapshot.score_version, html)
        self.assertIn(snapshot.scan_timestamp, html)
        self.assertIn("82%", html)  # evidence_coverage 0.82 rendered as a percent
        for gap in snapshot.gaps:
            self.assertIn(gap.code, html)
            gap_language = self.language.gap(gap.code)
            self.assertIn(gap_language.why_it_matters, html)
            self.assertIn(gap_language.what_a_fix_could_affect, html)
            self.assertIn(gap_language.limit, html)
            self.assertIn(gap_language.next_step, html)
            for evidence in gap.evidence:
                self.assertIn(evidence.evidence_id, html)
        self.assertIn("does not forecast revenue", html)

    def test_json_snapshot_matches_input_ids(self):
        snapshot = _load_snapshot(VALID_FIXTURE)
        result = render_report(snapshot, self.language, self.output_dir)
        written = json.loads(result.json_path.read_text(encoding="utf-8"))
        self.assertEqual(written["prospect_id"], snapshot.prospect_id)
        self.assertEqual(written["scan_id"], snapshot.scan_id)
        self.assertEqual(len(written["gaps"]), len(snapshot.gaps))


if __name__ == "__main__":
    unittest.main()
