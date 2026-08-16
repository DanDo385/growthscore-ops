"""Prospect and evidence ingestion services."""


from sqlalchemy import select
from sqlalchemy.orm import Session

from growthscore_ops.db.models import Evidence, MomentumObservation, Prospect
from growthscore_ops.domain.schemas import EvidenceCreate, MomentumObservationCreate, ProspectCreate


def create_prospect(session: Session, data: ProspectCreate) -> Prospect:
    prospect = Prospect(
        source_platform=data.source_platform,
        handle_or_shop_url=data.handle_or_shop_url,
        display_name=data.display_name,
        source_external_id=data.source_external_id,
    )
    session.add(prospect)
    session.flush()
    return prospect


def get_prospect(session: Session, prospect_id: str) -> Prospect | None:
    return session.get(Prospect, prospect_id)


def list_prospects(session: Session, *, limit: int = 100, offset: int = 0) -> list[Prospect]:
    stmt = select(Prospect).order_by(Prospect.created_at).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def add_evidence(session: Session, data: EvidenceCreate) -> Evidence:
    evidence = Evidence(
        prospect_id=data.prospect_id,
        field_name=data.field_name,
        observed_value=data.observed_value,
        verification_status=data.verification_status,
        source_url=data.source_url,
        source_platform=data.source_platform,
        collection_method=data.collection_method,
        observed_at=data.observed_at,
        expires_at=data.expires_at,
        excerpt=data.excerpt,
        content_hash=data.content_hash,
        collector_version=data.collector_version,
        terms_note=data.terms_note,
        error_code=data.error_code,
        error_detail=data.error_detail,
    )
    session.add(evidence)
    session.flush()
    return evidence


def list_evidence_for_prospect(session: Session, prospect_id: str) -> list[Evidence]:
    stmt = (
        select(Evidence)
        .where(Evidence.prospect_id == prospect_id)
        .order_by(Evidence.observed_at.desc())
    )
    return list(session.scalars(stmt))


def add_momentum_observation(
    session: Session, data: MomentumObservationCreate
) -> MomentumObservation:
    observation = MomentumObservation(
        prospect_id=data.prospect_id,
        platform=data.platform,
        signal_type=data.signal_type,
        value=data.value,
        unit=data.unit,
        window_start=data.window_start,
        window_end=data.window_end,
        is_velocity=data.is_velocity,
        verification_status=data.verification_status,
        evidence_id=data.evidence_id,
        observed_at=data.observed_at,
    )
    session.add(observation)
    session.flush()
    return observation


def list_momentum_observations(
    session: Session, prospect_id: str
) -> list[MomentumObservation]:
    stmt = (
        select(MomentumObservation)
        .where(MomentumObservation.prospect_id == prospect_id)
        .order_by(MomentumObservation.observed_at.desc())
    )
    return list(session.scalars(stmt))


def latest_momentum_by_signal(
    session: Session, prospect_id: str
) -> dict[str, MomentumObservation]:
    """Most recent observation per signal_type for a prospect."""
    latest: dict[str, MomentumObservation] = {}
    for observation in list_momentum_observations(session, prospect_id):
        key = observation.signal_type.value
        if key not in latest:
            latest[key] = observation
    return latest
