from __future__ import annotations

import json
import unittest
from pathlib import Path

import _pathfix  # noqa: F401

from growthscore_reports.registry import (
    CONFIGURATION_NEEDED,
    CUSTOM_BUILD_REVIEW,
    KNOWN_MODULE_CODES,
    TEMPLATED_FIT,
    RegistryValidationError,
    ScopeItem,
    evaluate_scope_fit,
    load_registry,
    registry_from_dict,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REGISTRY_PATH = REPO_ROOT / "business" / "service-modules.json"
SCOPE_FIXTURE = REPO_ROOT / "fixtures" / "reports" / "sample_scope_request.json"


def _load_raw_registry() -> dict:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


class RegistryValidationTests(unittest.TestCase):
    def test_real_registry_loads_and_covers_all_module_codes(self):
        registry = load_registry(REGISTRY_PATH)
        self.assertEqual(set(registry.modules.keys()), set(KNOWN_MODULE_CODES))

    def test_missing_module_code_rejected(self):
        data = _load_raw_registry()
        data["modules"] = [m for m in data["modules"] if m["code"] != "GBP_SETUP"]
        with self.assertRaises(RegistryValidationError):
            registry_from_dict(data)

    def test_duplicate_module_code_rejected(self):
        data = _load_raw_registry()
        data["modules"].append(dict(data["modules"][0]))
        with self.assertRaises(RegistryValidationError):
            registry_from_dict(data)

    def test_invalid_hours_range_rejected(self):
        data = _load_raw_registry()
        data["modules"][0]["operator_hours_min"] = 10
        data["modules"][0]["operator_hours_max"] = 2
        with self.assertRaises(RegistryValidationError):
            registry_from_dict(data)

    def test_unknown_module_code_rejected(self):
        data = _load_raw_registry()
        data["modules"][0]["code"] = "NOT_A_REAL_MODULE"
        with self.assertRaises(RegistryValidationError):
            registry_from_dict(data)


class ScopeFitTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(REGISTRY_PATH)

    def test_fully_specified_module_is_templated_fit(self):
        scope = [ScopeItem(module_code="SEO_IMPLEMENTATION", configuration={"scope": "title_meta_only"})]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, TEMPLATED_FIT)
        self.assertEqual(report.module_results[0].status, TEMPLATED_FIT)

    def test_missing_required_configuration_is_configuration_needed(self):
        scope = [ScopeItem(module_code="WEBSITE_BUILD", configuration={})]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, CONFIGURATION_NEEDED)

    def test_unsupported_configuration_value_is_custom_build_review(self):
        scope = [
            ScopeItem(
                module_code="CHATBOT_AGENT_DEPLOYMENT",
                configuration={"scope": "full_autonomous_sales", "channel": "sms"},
            )
        ]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, CUSTOM_BUILD_REVIEW)
        self.assertTrue(report.unsupported_requirements)

    def test_unregistered_module_code_is_custom_build_review(self):
        scope = [ScopeItem(module_code="DRONE_DELIVERY", configuration={})]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, CUSTOM_BUILD_REVIEW)
        self.assertIn("DRONE_DELIVERY", report.unsupported_requirements[0])

    def test_overall_status_is_worst_case_across_modules(self):
        scope = [
            ScopeItem(module_code="SEO_IMPLEMENTATION", configuration={"scope": "title_meta_only"}),
            ScopeItem(module_code="WEBSITE_BUILD", configuration={}),
            ScopeItem(
                module_code="CHATBOT_AGENT_DEPLOYMENT",
                configuration={"scope": "full_autonomous_sales", "channel": "sms"},
            ),
        ]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, CUSTOM_BUILD_REVIEW)
        statuses = {r.module_code: r.status for r in report.module_results}
        self.assertEqual(statuses["SEO_IMPLEMENTATION"], TEMPLATED_FIT)
        self.assertEqual(statuses["WEBSITE_BUILD"], CONFIGURATION_NEEDED)
        self.assertEqual(statuses["CHATBOT_AGENT_DEPLOYMENT"], CUSTOM_BUILD_REVIEW)

    def test_estimated_hours_are_labeled_estimate(self):
        scope = [ScopeItem(module_code="SEO_IMPLEMENTATION", configuration={"scope": "title_meta_only"})]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertIn("ESTIMATE", report.estimate_label.upper())
        self.assertGreater(report.estimated_standard_hours_max, 0)

    def test_custom_build_hours_excluded_from_standard_estimate(self):
        scope = [
            ScopeItem(
                module_code="CHATBOT_AGENT_DEPLOYMENT",
                configuration={"scope": "full_autonomous_sales", "channel": "sms"},
            )
        ]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.estimated_standard_hours_min, 0)
        self.assertEqual(report.estimated_standard_hours_max, 0)

    def test_fixture_scope_request_matches_expected_statuses(self):
        data = json.loads(SCOPE_FIXTURE.read_text(encoding="utf-8"))
        scope = [ScopeItem(module_code=i["module_code"], configuration=i.get("configuration", {})) for i in data["scope"]]
        report = evaluate_scope_fit(self.registry, scope)
        self.assertEqual(report.overall_status, CUSTOM_BUILD_REVIEW)

    def test_empty_scope_rejected(self):
        with self.assertRaises(RegistryValidationError):
            evaluate_scope_fit(self.registry, [])


if __name__ == "__main__":
    unittest.main()
