#!/usr/bin/env python3
"""Render one fixture prospect report to local HTML + JSON.

Usage:
    python3 scripts/reports/render_fixture.py [snapshot.json] [output_dir]

Defaults to fixtures/reports/sample_prospect_report.json and out/reports/.
No network access, no LLM calls: pure local file I/O.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from growthscore_reports import ProspectReportSnapshot, load_language_pack, render_report  # noqa: E402
from growthscore_reports.renderer import ReportRefused  # noqa: E402


def main() -> int:
    snapshot_path = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "fixtures" / "reports" / "sample_prospect_report.json"
    )
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO_ROOT / "out" / "reports"
    language_path = REPO_ROOT / "business" / "report-language-approved.json"

    data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    snapshot = ProspectReportSnapshot.from_dict(data)
    language = load_language_pack(language_path)

    try:
        result = render_report(snapshot, language, output_dir)
    except ReportRefused as exc:
        print(f"REFUSED: {exc}")
        for failure in exc.failures:
            print(f"  - {failure.code}: {failure.detail}")
        return 1

    print(f"HTML: {result.html_path}")
    print(f"JSON: {result.json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
