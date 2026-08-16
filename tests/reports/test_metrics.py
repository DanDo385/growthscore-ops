from __future__ import annotations

import unittest

import _pathfix  # noqa: F401

from growthscore_reports.metrics import ClientMetricsTemplate, MetricsValidationError


def _metric(name, **overrides):
    data = {
        "name": name,
        "source": "CRM contact_event table",
        "formula": "human replies / delivered initial messages",
        "period": "monthly",
        "owner": "operator",
        "verification_status": "verified_true",
    }
    data.update(overrides)
    return data


class ClientMetricsTemplateTests(unittest.TestCase):
    def test_exactly_three_metrics_accepted(self):
        template = ClientMetricsTemplate.from_dict(
            {
                "client_id": "client-0001",
                "metrics": [_metric("reply_rate"), _metric("mrr"), _metric("coverage")],
            }
        )
        self.assertEqual(len(template.metrics), 3)

    def test_two_metrics_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {"client_id": "client-0001", "metrics": [_metric("a"), _metric("b")]}
            )

    def test_four_metrics_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {
                    "client_id": "client-0001",
                    "metrics": [_metric("a"), _metric("b"), _metric("c"), _metric("d")],
                }
            )

    def test_zero_metrics_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict({"client_id": "client-0001", "metrics": []})

    def test_duplicate_metric_names_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {
                    "client_id": "client-0001",
                    "metrics": [_metric("reply_rate"), _metric("reply_rate"), _metric("mrr")],
                }
            )

    def test_invalid_period_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {
                    "client_id": "client-0001",
                    "metrics": [_metric("a", period="daily"), _metric("b"), _metric("c")],
                }
            )

    def test_invalid_verification_status_rejected(self):
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {
                    "client_id": "client-0001",
                    "metrics": [_metric("a", verification_status="probably"), _metric("b"), _metric("c")],
                }
            )

    def test_missing_field_rejected(self):
        bad_metric = _metric("a")
        del bad_metric["formula"]
        with self.assertRaises(MetricsValidationError):
            ClientMetricsTemplate.from_dict(
                {"client_id": "client-0001", "metrics": [bad_metric, _metric("b"), _metric("c")]}
            )


if __name__ == "__main__":
    unittest.main()
