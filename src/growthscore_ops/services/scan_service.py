"""Builds ScoringSnapshots from stored evidence and persists Scan/Gap results."""

from datetime import datetime

from sqlalchemy.orm import Session

from growthscore_ops.config import Settings, get_settings
from growthscore_ops.db.base import utcnow
from growthscore_ops.db.models import Evidence, Gap, Prospect, Scan
from growthscore_ops.domain.enums import (
    EvidenceFieldName,
    ProspectStatus,
    ScanStatus,
    VerificationStatus,
)
from growthscore_ops.domain.schemas import ResponsivenessInput, ScoreResult, ScoringSnapshot
from growthscore_ops.scoring.growth_score import compute_growth_score
from growthscore_ops.services.prospects import list_evidence_for_prospect

_EARLY_PROSPECT_STATUSES = frozenset(
    {ProspectStatus.DISCOVERED, ProspectStatus.NEEDS_EVIDENCE, ProspectStatus.ELIGIBLE}
)

_STATUS_FIELD_NAMES = (
    EvidenceFieldName.OWNED_WEBSITE,
    EvidenceFieldName.SEO_TITLE,
    EvidenceFieldName.SEO_META_DESCRIPTION,
    EvidenceFieldName.SEO_PRODUCT_COPY,
    EvidenceFieldName.SEO_STRUCTURED_DATA,
    EvidenceFieldName.EMAIL_CAPTURE,
    EvidenceFieldName.GBP_RELEVANT,
    EvidenceFieldName.GBP_PRESENCE,
    EvidenceFieldName.RESPONSIVENESS,
)


def _latest_by_field(evidences: list[Evidence]) -> dict[str, Evidence]:
    latest: dict[str, Evidence] = {}
    for e in evidences:
        current = latest.get(e.field_name)
        if current is None or e.observed_at > current.observed_at:
            latest[e.field_name] = e
    return latest


def _effective_status(
    evidence: Evidence | None, now: datetime, freshness_days: int
) -> VerificationStatus:
    if evidence is None:
        return VerificationStatus.UNKNOWN
    if evidence.expires_at is not None and evidence.expires_at < now:
        return VerificationStatus.STALE
    age_days = (now - evidence.observed_at).total_seconds() / 86400
    if age_days > freshness_days:
        return VerificationStatus.STALE
    return evidence.verification_status


def build_snapshot(
    evidences: list[Evidence], *, now: datetime, freshness_days: int
) -> ScoringSnapshot:
    latest = _latest_by_field(evidences)
    statuses: dict[str, VerificationStatus] = {
        field.value: _effective_status(latest.get(field.value), now, freshness_days)
        for field in _STATUS_FIELD_NAMES
    }

    responsiveness_evidence = latest.get(EvidenceFieldName.RESPONSIVENESS.value)
    responsiveness = ResponsivenessInput()
    if (
        responsiveness_evidence is not None
        and statuses[EvidenceFieldName.RESPONSIVENESS.value] == VerificationStatus.VERIFIED_TRUE
        and isinstance(responsiveness_evidence.observed_value, dict)
    ):
        payload = responsiveness_evidence.observed_value
        if payload.get("no_response_after_5_days"):
            responsiveness = ResponsivenessInput(observed=True, no_response_after_5_days=True)
        elif payload.get("response_time_minutes") is not None:
            responsiveness = ResponsivenessInput(
                observed=True, response_time_minutes=int(payload["response_time_minutes"])
            )

    evidence_ids_by_field = {
        field_name: [evidence.id] for field_name, evidence in latest.items()
    }
    observed_at_by_field = {
        field_name: evidence.observed_at for field_name, evidence in latest.items()
    }

    return ScoringSnapshot(
        owned_website_status=statuses[EvidenceFieldName.OWNED_WEBSITE.value],
        seo_title_status=statuses[EvidenceFieldName.SEO_TITLE.value],
        seo_meta_description_status=statuses[EvidenceFieldName.SEO_META_DESCRIPTION.value],
        seo_product_copy_status=statuses[EvidenceFieldName.SEO_PRODUCT_COPY.value],
        seo_structured_data_status=statuses[EvidenceFieldName.SEO_STRUCTURED_DATA.value],
        email_capture_status=statuses[EvidenceFieldName.EMAIL_CAPTURE.value],
        gbp_relevant_status=statuses[EvidenceFieldName.GBP_RELEVANT.value],
        gbp_status=statuses[EvidenceFieldName.GBP_PRESENCE.value],
        responsiveness=responsiveness,
        evidence_ids_by_field=evidence_ids_by_field,
        observed_at_by_field=observed_at_by_field,
    )


def run_scan(
    session: Session,
    prospect: Prospect,
    *,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> tuple[Scan, ScoreResult]:
    now = now or utcnow()
    settings = settings or get_settings()

    evidences = list_evidence_for_prospect(session, prospect.id)
    snapshot = build_snapshot(evidences, now=now, freshness_days=settings.evidence_freshness_days)
    result = compute_growth_score(snapshot, min_coverage=settings.publication_min_coverage)

    scan = Scan(
        prospect_id=prospect.id,
        started_at=now,
        finished_at=now,
        status=ScanStatus.COMPLETED if result.publication_eligible else ScanStatus.PARTIAL,
        score_version=result.score_version,
        collector_versions={"scoring_engine": result.score_version},
        coverage=result.evidence_coverage,
        growth_score=result.growth_score,
        blocker_codes=[code.value for code in result.blocker_codes],
    )
    session.add(scan)
    session.flush()

    for rank, gap in enumerate(result.top_gaps):
        session.add(
            Gap(
                scan_id=scan.id,
                prospect_id=prospect.id,
                code=gap.code,
                label=gap.label,
                criterion_weight=gap.criterion_weight,
                severity=gap.severity,
                evidence_ids=gap.evidence_ids,
                observed_fact=gap.observed_fact,
                mechanism_text_key=gap.mechanism_text_key,
                recommended_next_check=gap.recommended_next_check,
                rank=rank,
            )
        )

    prospect.growth_score = result.growth_score
    prospect.growth_score_version = result.score_version
    prospect.evidence_coverage = result.evidence_coverage
    prospect.top_gaps = [gap.code.value for gap in result.top_gaps]
    prospect.owned_website_status = snapshot.owned_website_status
    prospect.seo_basics_status = result.seo_basics_status
    prospect.email_capture_status = snapshot.email_capture_status
    prospect.gbp_relevant_status = snapshot.gbp_relevant_status
    prospect.gbp_status = snapshot.gbp_status
    prospect.responsiveness_status = result.responsiveness_status
    if snapshot.responsiveness.response_time_minutes is not None:
        prospect.response_time_minutes = snapshot.responsiveness.response_time_minutes
    prospect.last_scanned_at = now

    if prospect.status in _EARLY_PROSPECT_STATUSES:
        prospect.status = (
            ProspectStatus.ELIGIBLE if result.publication_eligible else ProspectStatus.NEEDS_EVIDENCE
        )

    session.flush()
    return scan, result
