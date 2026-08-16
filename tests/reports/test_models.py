from __future__ import annotations

import unittest

import _pathfix  # noqa: F401

from growthscore_reports.models import ProspectReportSnapshot, SnapshotValidationError


def _base_snapshot_dict(**overrides):
    data = {
        "prospect_id": "prospect-0001",
        "scan_id": "scan-0001",
        "display_name": "Example Shop",
        "source_platform": "etsy",
        "growth_score": 50,
        "score_version": "gs-0.1.0",
        "scan_timestamp": "2026-08-10T14:32:00Z",
        "evidence_coverage": 0.9,
        "publication_eligible": True,
        "website_status": "verified_true",
        "gaps": [],
        "unknowns": [],
        "blockers": [],
    }
    data.update(overrides)
    return data


class ModelValidationTests(unittest.TestCase):
    def test_valid_snapshot_parses(self):
        snapshot = ProspectReportSnapshot.from_dict(_base_snapshot_dict())
        self.assertEqual(snapshot.prospect_id, "prospect-0001")

    def test_rejects_unsafe_prospect_id(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(prospect_id="My Shop! <script>"))

    def test_rejects_path_traversal_scan_id(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(scan_id="../../etc/passwd"))

    def test_rejects_unknown_source_platform(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(source_platform="facebook"))

    def test_rejects_too_many_gaps(self):
        gap = {
            "code": "NO_EMAIL_CAPTURE",
            "observed_fact": "fact",
            "evidence": [{"evidence_id": "ev-1"}],
        }
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(gaps=[gap] * 5))

    def test_accepts_max_gaps(self):
        gap = {
            "code": "NO_EMAIL_CAPTURE",
            "observed_fact": "fact",
            "evidence": [{"evidence_id": "ev-1"}],
        }
        snapshot = ProspectReportSnapshot.from_dict(_base_snapshot_dict(gaps=[gap] * 4))
        self.assertEqual(len(snapshot.gaps), 4)

    def test_rejects_non_canonical_gap_code(self):
        gap = {
            "code": "TOTALLY_MADE_UP_GAP",
            "observed_fact": "fact",
            "evidence": [{"evidence_id": "ev-1"}],
        }
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(gaps=[gap]))

    def test_gap_entry_has_no_mechanism_key_indirection(self):
        gap = {
            "code": "NO_EMAIL_CAPTURE",
            "observed_fact": "fact",
            "evidence": [{"evidence_id": "ev-1"}],
        }
        snapshot = ProspectReportSnapshot.from_dict(_base_snapshot_dict(gaps=[gap]))
        self.assertFalse(hasattr(snapshot.gaps[0], "mechanism_key"))
        self.assertFalse(hasattr(snapshot.gaps[0], "next_step_key"))

    def test_rejects_out_of_range_growth_score(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(growth_score=150))

    def test_null_growth_score_allowed(self):
        snapshot = ProspectReportSnapshot.from_dict(_base_snapshot_dict(growth_score=None))
        self.assertIsNone(snapshot.growth_score)

    def test_rejects_invalid_website_status(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(website_status="maybe"))

    def test_rejects_non_bool_publication_eligible(self):
        with self.assertRaises(SnapshotValidationError):
            ProspectReportSnapshot.from_dict(_base_snapshot_dict(publication_eligible="yes"))


if __name__ == "__main__":
    unittest.main()
