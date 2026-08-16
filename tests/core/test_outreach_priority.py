from growthscore_ops.domain.enums import Lane, PriorityBlockerCode
from growthscore_ops.scoring.outreach_priority import (
    compute_priority,
    eligible_for_high_intent,
    eligible_for_volume,
    momentum_percentile,
)


def test_momentum_percentile_basic():
    cohort = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert momentum_percentile(cohort, 5.0) == 1.0
    assert momentum_percentile(cohort, 1.0) == 0.2
    assert momentum_percentile([], 5.0) == 0.0


def test_priority_weighted_sum_matches_spec_weights():
    result = compute_priority(
        growth_score=40,  # gap_opportunity = 0.60
        momentum_percentile_value=0.80,
        evidence_coverage=1.0,
        days_since_observation=0,  # recency component = 1.0
        has_fixable_verified_gap=True,
        has_contact_route=True,
        suppressed=False,
        publication_eligible=True,
    )
    expected = 100 * (0.45 * 0.80 + 0.35 * 0.60 + 0.15 * 1.0 + 0.05 * 1.0)
    assert result.outreach_priority == round(expected, 4)
    assert result.blocker_codes == []


def test_momentum_not_comparable_blocks_priority_and_keeps_out_of_lane_assignment():
    result = compute_priority(
        growth_score=40,
        momentum_percentile_value=None,
        evidence_coverage=0.9,
        days_since_observation=None,
        has_fixable_verified_gap=True,
        has_contact_route=True,
        suppressed=False,
        publication_eligible=True,
    )
    assert result.outreach_priority is None
    assert PriorityBlockerCode.MOMENTUM_NOT_COMPARABLE in result.blocker_codes
    assert result.lane == Lane.UNASSIGNED


def test_suppressed_and_gap_blockers_recorded_even_when_score_computed():
    result = compute_priority(
        growth_score=40,
        momentum_percentile_value=0.5,
        evidence_coverage=0.9,
        days_since_observation=1,
        has_fixable_verified_gap=False,
        has_contact_route=False,
        suppressed=True,
        publication_eligible=False,
    )
    assert PriorityBlockerCode.SUPPRESSED in result.blocker_codes
    assert PriorityBlockerCode.NO_FIXABLE_GAP in result.blocker_codes
    assert PriorityBlockerCode.NO_CONTACT_ROUTE in result.blocker_codes
    assert PriorityBlockerCode.PUBLICATION_GATE_FAILED in result.blocker_codes


def test_recency_component_decays_with_age():
    fresh = compute_priority(
        growth_score=50,
        momentum_percentile_value=0.5,
        evidence_coverage=0.9,
        days_since_observation=0,
        has_fixable_verified_gap=True,
        has_contact_route=True,
        suppressed=False,
        publication_eligible=True,
    )
    stale = compute_priority(
        growth_score=50,
        momentum_percentile_value=0.5,
        evidence_coverage=0.9,
        days_since_observation=60,
        has_fixable_verified_gap=True,
        has_contact_route=True,
        suppressed=False,
        publication_eligible=True,
    )
    assert fresh.outreach_priority > stale.outreach_priority


def test_high_intent_eligibility_requires_all_gates():
    base_kwargs = dict(
        priority_rank_fraction=0.05,
        momentum_percentile_value=0.85,
        evidence_coverage=0.85,
        has_fixable_verified_gap=True,
        suppressed=False,
        top_priority_fraction=0.10,
        momentum_threshold_percentile=0.80,
        min_coverage=0.80,
    )
    assert eligible_for_high_intent(**base_kwargs) is True

    assert eligible_for_high_intent(**{**base_kwargs, "priority_rank_fraction": 0.50}) is False
    assert eligible_for_high_intent(**{**base_kwargs, "momentum_percentile_value": 0.5}) is False
    assert eligible_for_high_intent(**{**base_kwargs, "momentum_percentile_value": None}) is False
    assert eligible_for_high_intent(**{**base_kwargs, "evidence_coverage": 0.5}) is False
    assert eligible_for_high_intent(**{**base_kwargs, "has_fixable_verified_gap": False}) is False
    assert eligible_for_high_intent(**{**base_kwargs, "suppressed": True}) is False


def test_volume_eligibility_and_high_intent_precedence():
    assert (
        eligible_for_volume(
            publication_eligible=True,
            has_fixable_verified_gap=True,
            has_contact_route=True,
            suppressed=False,
            is_high_intent=False,
        )
        is True
    )
    assert (
        eligible_for_volume(
            publication_eligible=True,
            has_fixable_verified_gap=True,
            has_contact_route=True,
            suppressed=False,
            is_high_intent=True,
        )
        is False
    )
    assert (
        eligible_for_volume(
            publication_eligible=False,
            has_fixable_verified_gap=True,
            has_contact_route=True,
            suppressed=False,
            is_high_intent=False,
        )
        is False
    )
