"""CRM contract: draft context, contact events, follow-up cadence, replies.

Section 9 of docs/SYSTEM_SPEC.md. Sending remains human-gated: this module
only prefills drafts and records events/replies a human has already approved
or observed; it never dispatches anything itself.
"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from growthscore_ops.db.base import utcnow
from growthscore_ops.db.models import ContactEvent, FollowUp, Gap, Prospect, Reply, Scan
from growthscore_ops.domain.enums import (
    PAID_CONVERSION_STAGES,
    ContactEventType,
    ConversionStage,
    FollowUpCancelReason,
    FollowUpStatus,
    Lane,
    ProspectStatus,
    ReplyClassification,
)
from growthscore_ops.domain.schemas import (
    ContactEventCreate,
    CrmDraftContext,
    CrmDraftFollowUp,
    GapResult,
    ReplyCreate,
)

FOLLOW_UP_SEQUENCE_DAYS = (0, 3, 8)

_PRE_CONTACT_STATUSES = frozenset(
    {
        ProspectStatus.DISCOVERED,
        ProspectStatus.NEEDS_EVIDENCE,
        ProspectStatus.ELIGIBLE,
        ProspectStatus.QUEUED,
    }
)


def _latest_scan(session: Session, prospect_id: str) -> Scan | None:
    stmt = (
        select(Scan)
        .where(Scan.prospect_id == prospect_id)
        .order_by(Scan.finished_at.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def _gaps_for_scan(session: Session, scan_id: str) -> list[Gap]:
    stmt = select(Gap).where(Gap.scan_id == scan_id).order_by(Gap.rank)
    return list(session.scalars(stmt))


def build_draft_context(
    session: Session, prospect: Prospect, *, now: datetime | None = None
) -> CrmDraftContext:
    now = now or utcnow()
    latest_scan = _latest_scan(session, prospect.id)
    publication_eligible = bool(latest_scan and not latest_scan.blocker_codes)

    gap_rows = _gaps_for_scan(session, latest_scan.id) if latest_scan else []
    gaps = [
        GapResult(
            code=g.code,
            label=g.label,
            criterion_weight=g.criterion_weight,
            severity=g.severity,
            evidence_ids=g.evidence_ids,
            observed_fact=g.observed_fact,
            mechanism_text_key=g.mechanism_text_key,
            recommended_next_check=g.recommended_next_check,
        )
        for g in gap_rows
    ]
    evidence_ids = sorted({eid for g in gaps for eid in g.evidence_ids})

    # Approved factual template variables only: numbers and evidence-linked
    # observed facts, never inferred revenue/traffic/impact language.
    template_variables = {
        "handle_or_shop_url": prospect.handle_or_shop_url,
        "growth_score": prospect.growth_score,
        "growth_score_version": prospect.growth_score_version,
        "evidence_coverage": prospect.evidence_coverage,
        "top_gap_labels": [g.label for g in gaps],
        "top_gap_observed_facts": [g.observed_fact for g in gaps],
    }

    follow_ups = list(
        session.scalars(
            select(FollowUp)
            .where(FollowUp.prospect_id == prospect.id)
            .order_by(FollowUp.sequence_day)
        )
    )

    return CrmDraftContext(
        prospect_id=prospect.id,
        handle_or_shop_url=prospect.handle_or_shop_url,
        growth_score=prospect.growth_score,
        growth_score_version=prospect.growth_score_version,
        evidence_coverage=prospect.evidence_coverage,
        top_gaps=gaps,
        evidence_ids=evidence_ids,
        template_variables=template_variables,
        due_follow_ups=[
            CrmDraftFollowUp(sequence_day=f.sequence_day, due_at=f.due_at, status=f.status.value)
            for f in follow_ups
        ],
        publication_eligible=publication_eligible,
    )


def generate_followup_cadence(
    session: Session, prospect: Prospect, *, initial_contact_at: datetime
) -> list[FollowUp]:
    """Idempotently ensure day 0/3/8 follow-up rows exist for one initial contact."""
    existing = {
        f.sequence_day: f
        for f in session.scalars(
            select(FollowUp).where(
                FollowUp.prospect_id == prospect.id,
                FollowUp.initial_contact_at == initial_contact_at,
            )
        )
    }
    created: list[FollowUp] = []
    for day in FOLLOW_UP_SEQUENCE_DAYS:
        if day in existing:
            created.append(existing[day])
            continue
        follow_up = FollowUp(
            prospect_id=prospect.id,
            initial_contact_at=initial_contact_at,
            sequence_day=day,
            due_at=initial_contact_at + timedelta(days=day),
            status=FollowUpStatus.SENT if day == 0 else FollowUpStatus.PLANNED,
        )
        session.add(follow_up)
        created.append(follow_up)
    session.flush()
    return created


def _cancel_remaining_followups(
    session: Session, prospect_id: str, *, as_of: datetime, reason: FollowUpCancelReason
) -> int:
    stmt = select(FollowUp).where(
        FollowUp.prospect_id == prospect_id,
        FollowUp.status.in_([FollowUpStatus.PLANNED, FollowUpStatus.DRAFTED, FollowUpStatus.APPROVED]),
    )
    cancelled = 0
    for follow_up in session.scalars(stmt):
        follow_up.status = FollowUpStatus.CANCELLED
        follow_up.cancel_reason = reason
        cancelled += 1
    return cancelled


def record_contact_event(
    session: Session, prospect: Prospect, data: ContactEventCreate, *, now: datetime | None = None
) -> ContactEvent:
    now = now or utcnow()
    event = ContactEvent(
        prospect_id=prospect.id,
        occurred_at=data.occurred_at,
        event_type=data.event_type,
        channel=data.channel,
        template_id=data.template_id,
        rendered_message_hash=data.rendered_message_hash,
        evidence_snapshot_id=data.evidence_snapshot_id,
        growth_score_at_contact=prospect.growth_score,
        lane_at_contact=prospect.lane,
        operator_approved_by=data.operator_approved_by,
    )
    session.add(event)
    session.flush()

    if data.event_type == ContactEventType.INITIAL_SENT:
        generate_followup_cadence(session, prospect, initial_contact_at=data.occurred_at)
        if prospect.status in _PRE_CONTACT_STATUSES:
            prospect.status = ProspectStatus.CONTACTED
    elif data.event_type == ContactEventType.SUPPRESSED:
        _cancel_remaining_followups(
            session, prospect.id, as_of=data.occurred_at, reason=FollowUpCancelReason.SUPPRESSED
        )
        prospect.status = ProspectStatus.SUPPRESSED
    elif data.event_type == ContactEventType.WON:
        _cancel_remaining_followups(
            session, prospect.id, as_of=data.occurred_at, reason=FollowUpCancelReason.CONVERTED
        )
        prospect.status = ProspectStatus.CONVERTED
    elif data.event_type == ContactEventType.LOST:
        _cancel_remaining_followups(
            session, prospect.id, as_of=data.occurred_at, reason=FollowUpCancelReason.MANUAL
        )
        prospect.status = ProspectStatus.DISQUALIFIED

    session.flush()
    return event


def record_reply(
    session: Session, prospect: Prospect, data: ReplyCreate, *, now: datetime | None = None
) -> Reply:
    now = now or utcnow()
    reply = Reply(
        prospect_id=prospect.id,
        contact_event_id=data.contact_event_id,
        occurred_at=data.occurred_at,
        reply_classification=data.reply_classification,
        conversion_stage=data.conversion_stage,
        failure_reason_code=data.failure_reason_code,
        failure_reason_note=data.failure_reason_note,
    )
    session.add(reply)
    session.flush()

    if data.reply_classification == ReplyClassification.OPT_OUT:
        _cancel_remaining_followups(
            session, prospect.id, as_of=data.occurred_at, reason=FollowUpCancelReason.OPT_OUT
        )
        prospect.status = ProspectStatus.SUPPRESSED
    else:
        # Any reply, positive or not, means the cadence has served its purpose.
        _cancel_remaining_followups(
            session, prospect.id, as_of=data.occurred_at, reason=FollowUpCancelReason.REPLY_RECEIVED
        )
        if data.conversion_stage in PAID_CONVERSION_STAGES:
            prospect.status = ProspectStatus.CONVERTED
        elif data.conversion_stage == ConversionStage.LOST:
            prospect.status = ProspectStatus.DISQUALIFIED
        elif data.reply_classification != ReplyClassification.AUTOMATED:
            prospect.status = ProspectStatus.REPLIED

    session.flush()
    return reply


def due_followups(
    session: Session, *, as_of: datetime | None = None, lane: Lane | None = None
) -> list[FollowUp]:
    as_of = as_of or utcnow()
    stmt = select(FollowUp).where(
        FollowUp.status == FollowUpStatus.PLANNED, FollowUp.due_at <= as_of
    )
    if lane is not None:
        stmt = stmt.join(Prospect, Prospect.id == FollowUp.prospect_id).where(Prospect.lane == lane)
    stmt = stmt.order_by(FollowUp.due_at)
    return list(session.scalars(stmt))
