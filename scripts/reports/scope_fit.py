#!/usr/bin/env python3
"""Compare a proposed client scope with the registered service-module capabilities.

Usage:
    python3 scripts/reports/scope_fit.py [scope_request.json]

Defaults to fixtures/reports/sample_scope_request.json. No network access.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from growthscore_reports.registry import ScopeItem, evaluate_scope_fit, load_registry  # noqa: E402


def main() -> int:
    scope_path = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "fixtures" / "reports" / "sample_scope_request.json"
    )
    registry_path = REPO_ROOT / "business" / "service-modules.json"

    data = json.loads(scope_path.read_text(encoding="utf-8"))
    scope = [ScopeItem(module_code=i["module_code"], configuration=i.get("configuration", {})) for i in data["scope"]]

    registry = load_registry(registry_path)
    report = evaluate_scope_fit(registry, scope)

    print(f"overall_status: {report.overall_status}")
    print(f"estimated_standard_hours: {report.estimated_standard_hours_min}-{report.estimated_standard_hours_max} ({report.estimate_label})")
    print("module_results:")
    for r in report.module_results:
        print(f"  - {r.module_code}: {r.status}")
        for req in r.unsupported_requirements:
            print(f"      unsupported: {req}")
    if report.unsupported_requirements:
        print("unsupported_requirements (flattened):")
        for req in report.unsupported_requirements:
            print(f"  - {req}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
