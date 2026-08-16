"""Outreach Priority v0.1 engine (docs/SYSTEM_SPEC.md section 6).

Momentum must be normalized within the same platform, signal type, and a
comparable observation window before it reaches this module (see
`momentum_percentile` and services/priority_service.py for the cohort logic).
This module itself stays a pure function of already-normalized inputs so the
weighting math is directly unit-testable.
"""

import math

from growthscore_ops.domain.enums import Lane, PriorityBlockerCode
from growthscore_ops.domain.schemas import PriorityResult

PRIORITY_VERSION = "outreach_priority_v0.1"

WEIGHT_MOMENTUM_PERCENTILE = 0.45
WEIGHT_GAP_OPPORTUNITY = 0.35
WEIGHT_EVIDENCE_COVERAGE = 0.15
WEIGHT_OBSERVATION_RECENCY = 0.05

RECENCY_HALF_LIFE_DAYS_DEFAULT = 14.0


def momentum_percentile(cohort_values: list[float], value: float) -> float:
    """Fraction of the comparable cohort at or below `value`, in [0, 1].

    Cohort must already be filtered to the same platform, signal_type, and a
    comparable observation window by the caller; cross-platform raw counts are
    not comparable per spec section 6.
    """
    if not cohort_values:
        return 0.0
    at_or_below = sum(1 for v in cohort_values if v <= value)
    return at_or_below / len(cohort_values)


def observation_recency_component(
    days_since_observation: float | None, half_life_days: float = RECENCY_HALF_LIFE_DAYS_DEFAULT
) -> float:
    if days_since_observation is None:
        return 0.0
    if days_since_observation <= 0:
        return 1.0
    return math.pow(0.5, days_since_observation / half_life_days)


def compute_priority(
    *,
    growth_score: int | None,
    momentum_percentile_value: float | None,
    evidence_coverage: float,
    days_since_observation: float | None,
    has_fixable_verified_gap: bool,
    has_contact_route: bool,
    suppressed: bool,
    publication_eligible: bool,
    recency_half_life_days: float = RECENCY_HALF_LIFE_DAYS_DEFAULT,
) -> PriorityResult:
    blocker_codes: list[PriorityBlockerCode] = []

    if suppressed:
        blocker_codes.append(PriorityBlockerCode.SUPPRESSED)
    if not has_fixable_verified_gap:
        blocker_codes.append(PriorityBlockerCode.NO_FIXABLE_GAP)
    if not has_contact_route:
        blocker_codes.append(PriorityBlockerCode.NO_CONTACT_ROUTE)
    if not publication_eligible:
        blocker_codes.append(PriorityBlockerCode.PUBLICATION_GATE_FAILED)

    if momentum_percentile_value is None or growth_score is None:
        if momentum_percentile_value is None:
            blocker_codes.insert(0, PriorityBlockerCode.MOMENTUM_NOT_COMPARABLE)
        return PriorityResult(
            outreach_priority=None,
            priority_version=PRIORITY_VERSION,
            momentum_percentile=momentum_percentile_value,
            gap_opportunity=None,
            evidence_coverage_component=None,
            observation_recency_component=None,
            lane=Lane.UNASSIGNED,
            blocker_codes=blocker_codes,
        )

    gap_opportunity = (100 - growth_score) / 100
    recency_component = observation_recency_component(days_since_observation, recency_half_life_days)

    outreach_priority = 100 * (
        WEIGHT_MOMENTUM_PERCENTILE * momentum_percentile_value
        + WEIGHT_GAP_OPPORTUNITY * gap_opportunity
        + WEIGHT_EVIDENCE_COVERAGE * evidence_coverage
        + WEIGHT_OBSERVATION_RECENCY * recency_component
    )

    return PriorityResult(
        outreach_priority=round(outreach_priority, 4),
        priority_version=PRIORITY_VERSION,
        momentum_percentile=momentum_percentile_value,
        gap_opportunity=round(gap_opportunity, 4),
        evidence_coverage_component=round(evidence_coverage, 4),
        observation_recency_component=round(recency_component, 4),
        lane=Lane.UNASSIGNED,
        blocker_codes=blocker_codes,
    )


def eligible_for_high_intent(
    *,
    priority_rank_fraction: float,
    momentum_percentile_value: float | None,
    evidence_coverage: float,
    has_fixable_verified_gap: bool,
    suppressed: bool,
    top_priority_fraction: float,
    momentum_threshold_percentile: float,
    min_coverage: float,
) -> bool:
    if suppressed or not has_fixable_verified_gap:
        return False
    if momentum_percentile_value is None or momentum_percentile_value < momentum_threshold_percentile:
        return False
    if evidence_coverage < min_coverage:
        return False
    return priority_rank_fraction <= top_priority_fraction


def eligible_for_volume(
    *,
    publication_eligible: bool,
    has_fixable_verified_gap: bool,
    has_contact_route: bool,
    suppressed: bool,
    is_high_intent: bool,
) -> bool:
    if suppressed or is_high_intent:
        return False
    return publication_eligible and has_fixable_verified_gap and has_contact_route
