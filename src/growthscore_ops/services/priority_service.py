"""Momentum normalization, Outreach Priority scoring, and lane assignment.

The pure weighting math lives in scoring/outreach_priority.py; this module
supplies the cohort context (comparable momentum percentiles, priority-rank
fraction across the eligible pool) that math needs, and persists results.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from growthscore_ops.config import Settings, get_settings
from growthscore_ops.db.base import utcnow
from growthscore_ops.db.models import MomentumObservation, Prospect, Scan
from growthscore_ops.domain.enums import Lane, ProspectStatus, VerificationStatus
from growthscore_ops.domain.schemas import PriorityResult
from growthscore_ops.scoring.outreach_priority import (
    compute_priority,
    eligible_for_high_intent,
    eligible_for_volume,
    momentum_percentile,
)


@dataclass
class _MomentumPick:
    value: float
    platform: str
    signal_type: str
    unit: str
    observed_at: datetime


def _comparable_key(observation: MomentumObservation) -> tuple[str, str, str]:
    return (observation.platform.value, observation.signal_type.value, observation.unit)


def _primary_momentum(observations: list[MomentumObservation]) -> _MomentumPick | None:
    """Most recent verified (or partial) observation for a prospect, if any."""
    candidates = [
        o
        for o in observations
        if o.verification_status in (VerificationStatus.VERIFIED_TRUE, VerificationStatus.PARTIAL)
    ]
    if not candidates:
        return None
    latest = max(candidates, key=lambda o: o.observed_at)
    return _MomentumPick(
        value=latest.value,
        platform=latest.platform.value,
        signal_type=latest.signal_type.value,
        unit=latest.unit,
        observed_at=latest.observed_at,
    )


def _latest_scan(session: Session, prospect_id: str) -> Scan | None:
    stmt = (
        select(Scan)
        .where(Scan.prospect_id == prospect_id)
        .order_by(Scan.finished_at.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def _has_contact_route(prospect: Prospect) -> bool:
    return bool(prospect.handle_or_shop_url) and prospect.status != ProspectStatus.SUPPRESSED


def compute_priorities_for_cohort(
    session: Session,
    prospects: list[Prospect],
    *,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> dict[str, PriorityResult]:
    """Compute (but do not persist) priority results for a cohort of prospects.

    Momentum percentiles are computed within this same call's cohort, grouped
    by (platform, signal_type, unit) so cross-platform raw counts never mix.
    """
    now = now or utcnow()
    settings = settings or get_settings()

    all_momentum: dict[str, list[MomentumObservation]] = {}
    for prospect in prospects:
        stmt = select(MomentumObservation).where(MomentumObservation.prospect_id == prospect.id)
        all_momentum[prospect.id] = list(session.scalars(stmt))

    picks: dict[str, _MomentumPick | None] = {
        p.id: _primary_momentum(all_momentum[p.id]) for p in prospects
    }

    cohorts: dict[tuple[str, str, str], list[float]] = {}
    for pick in picks.values():
        if pick is None:
            continue
        key = (pick.platform, pick.signal_type, pick.unit)
        cohorts.setdefault(key, []).append(pick.value)

    results: dict[str, PriorityResult] = {}
    for prospect in prospects:
        pick = picks[prospect.id]
        pct = None
        days_since = None
        if pick is not None:
            key = (pick.platform, pick.signal_type, pick.unit)
            cohort_values = cohorts[key]
            # A cohort of one prospect has no comparable peers.
            pct = momentum_percentile(cohort_values, pick.value) if len(cohort_values) > 1 else None
            days_since = (now - pick.observed_at).total_seconds() / 86400

        latest_scan = _latest_scan(session, prospect.id)
        publication_eligible = bool(latest_scan and not latest_scan.blocker_codes)

        results[prospect.id] = compute_priority(
            growth_score=prospect.growth_score,
            momentum_percentile_value=pct,
            evidence_coverage=prospect.evidence_coverage or 0.0,
            days_since_observation=days_since,
            has_fixable_verified_gap=bool(prospect.top_gaps),
            has_contact_route=_has_contact_route(prospect),
            suppressed=prospect.status == ProspectStatus.SUPPRESSED,
            publication_eligible=publication_eligible,
        )
    return results


def assign_lanes_and_persist(
    session: Session,
    prospects: list[Prospect],
    *,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> dict[str, PriorityResult]:
    """Compute priorities, resolve lanes across the cohort, and persist both."""
    now = now or utcnow()
    settings = settings or get_settings()

    results = compute_priorities_for_cohort(session, prospects, now=now, settings=settings)

    ranked = sorted(
        (p for p in prospects if results[p.id].outreach_priority is not None),
        key=lambda p: results[p.id].outreach_priority,
        reverse=True,
    )
    total_ranked = len(ranked)

    for rank, prospect in enumerate(ranked, start=1):
        result = results[prospect.id]
        rank_fraction = rank / total_ranked if total_ranked else 1.0
        latest_scan = _latest_scan(session, prospect.id)
        publication_eligible = bool(latest_scan and not latest_scan.blocker_codes)

        is_high_intent = eligible_for_high_intent(
            priority_rank_fraction=rank_fraction,
            momentum_percentile_value=result.momentum_percentile,
            evidence_coverage=prospect.evidence_coverage or 0.0,
            has_fixable_verified_gap=bool(prospect.top_gaps),
            suppressed=prospect.status == ProspectStatus.SUPPRESSED,
            top_priority_fraction=settings.high_intent_top_priority_fraction,
            momentum_threshold_percentile=settings.high_intent_momentum_percentile,
            min_coverage=settings.high_intent_min_coverage,
        )
        is_volume = eligible_for_volume(
            publication_eligible=publication_eligible,
            has_fixable_verified_gap=bool(prospect.top_gaps),
            has_contact_route=_has_contact_route(prospect),
            suppressed=prospect.status == ProspectStatus.SUPPRESSED,
            is_high_intent=is_high_intent,
        )
        lane = Lane.HIGH_INTENT if is_high_intent else Lane.VOLUME if is_volume else Lane.UNASSIGNED
        result.lane = lane

        prospect.outreach_priority = result.outreach_priority
        prospect.priority_version = result.priority_version
        prospect.lane = lane
        if lane in (Lane.HIGH_INTENT, Lane.VOLUME) and prospect.status == ProspectStatus.ELIGIBLE:
            prospect.status = ProspectStatus.QUEUED

    for prospect in prospects:
        if prospect.id not in {p.id for p in ranked}:
            result = results[prospect.id]
            prospect.outreach_priority = result.outreach_priority
            prospect.priority_version = result.priority_version
            prospect.lane = Lane.UNASSIGNED

    session.flush()
    return results
