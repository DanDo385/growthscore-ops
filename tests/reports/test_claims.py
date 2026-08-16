from __future__ import annotations

import unittest

import _pathfix  # noqa: F401

from growthscore_reports.claims import (
    ProhibitedClaimError,
    assert_no_prohibited_claims,
    find_prohibited_claims,
)


class ProhibitedClaimTests(unittest.TestCase):
    def test_clean_observed_fact_passes(self):
        self.assertEqual(find_prohibited_claims("The sampled product page had no meta description."), [])

    def test_dollar_amount_flagged(self):
        violations = find_prohibited_claims("This could be worth $500 per month.")
        self.assertTrue(violations)

    def test_guarantee_flagged(self):
        violations = find_prohibited_claims("We guarantee more sales.")
        self.assertTrue(any(v.reason == "guarantee claim" for v in violations))

    def test_roi_flagged(self):
        violations = find_prohibited_claims("Expect strong ROI from this fix.")
        self.assertTrue(violations)

    def test_return_on_investment_flagged(self):
        violations = find_prohibited_claims("This has a positive return on investment.")
        self.assertTrue(violations)

    def test_banned_phrase_flagged(self):
        violations = find_prohibited_claims("Here is the revenue you are losing today.")
        self.assertTrue(any(v.reason == "banned phrase" for v in violations))

    def test_causal_revenue_claim_flagged(self):
        violations = find_prohibited_claims("Adding this will increase your revenue significantly.")
        self.assertTrue(any("causal" in v.reason for v in violations))

    def test_causal_traffic_claim_flagged_reverse_order(self):
        violations = find_prohibited_claims("Your traffic will grow once this is fixed.")
        self.assertTrue(any("causal" in v.reason for v in violations))

    def test_mechanism_language_without_causal_claim_passes(self):
        text = (
            "A page-specific meta description gives search engines and link "
            "previews a clearer summary of the page. This scan does not "
            "estimate traffic impact."
        )
        self.assertEqual(find_prohibited_claims(text), [])

    def test_assert_raises_on_violation(self):
        with self.assertRaises(ProhibitedClaimError):
            assert_no_prohibited_claims("We guarantee $1000 more in sales.", source="test")

    def test_assert_passes_on_clean_text(self):
        assert_no_prohibited_claims("No signup form was found on the sampled homepage.", source="test")


if __name__ == "__main__":
    unittest.main()
