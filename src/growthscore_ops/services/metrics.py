"""Review metrics aggregation (docs/SYSTEM_SPEC.md section 12)."""

from collections import Counter
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from growthscore_ops.db.models import ContactEvent, Gap, Reply, RevenueEvent, Scan, TimeEntry
from growthscore_ops.domain.enums import (
    PAID_CONVERSION_STAGES,
    ContactEventType,
    ReplyClassification,
    RevenueType,
    TimeEntryCategory,
)
from growthscore_ops.domain.schemas import ReviewMetrics

REPORT_CONVERSION_REVIEW_THRESHOLD_COUNT = 100
REPORT_CONVERSION_MIN_RATE = 0.15
DIAGNOSE_REPORT_OR_PITCH_FLAG = "DIAGNOSE_REPORT_OR_PITCH"
TEMPLATE_ECONOMICS_DECLINING_FLAG = "TEMPLATE_ECONOMICS_DECLINING"


def _mrr_as_of(session: Session, as_of_date) -> Decimal:
    stmt = select(RevenueEvent).where(
        RevenueEvent.revenue_type == RevenueType.RECURRING,
        RevenueEvent.effective_start_date <= as_of_date,
    )
    total = Decimal("0")
    for event in session.scalars(stmt):
        if event.effective_end_date is None or event.effective_end_date >= as_of_date:
            total += event.amount
    return total


def _hours_by_category(
    session: Session, period_start_date, period_end_date, category: TimeEntryCategory
) -> float:
    stmt = select(TimeEntry).where(
        TimeEntry.category == category,
        TimeEntry.work_date >= period_start_date,
        TimeEntry.work_date <= period_end_date,
    )
    return sum(entry.hours for entry in session.scalars(stmt))


def _cumulative_reports_and_conversion(
    session: Session, up_to: datetime
) -> tuple[int, int]:
    report_events = list(
        session.scalars(
            select(ContactEvent).where(
                ContactEvent.event_type == ContactEventType.REPORT_SENT,
                ContactEvent.occurred_at <= up_to,
            )
        )
    )
    reported_prospect_ids = {e.prospect_id for e in report_events}
    reports_delivered = len(report_events)

    paid_prospect_ids: set[str] = set()
    if reported_prospect_ids:
        replies = session.scalars(
            select(Reply).where(
                Reply.prospect_id.in_(reported_prospect_ids), Reply.occurred_at <= up_to
            )
        )
        for reply in replies:
            if reply.conversion_stage in PAID_CONVERSION_STAGES:
                paid_prospect_ids.add(reply.prospect_id)
    return reports_delivered, len(paid_prospect_ids)


def aggregate_review_metrics(
    session: Session,
    period_start: datetime,
    period_end: datetime,
) -> ReviewMetrics:
    scanned_prospect_ids = {
        scan.prospect_id
        for scan in session.scalars(
            select(Scan).where(
                Scan.finished_at >= period_start,
                Scan.finished_at <= period_end,
                Scan.growth_score.is_not(None),
            )
        )
    }

    contact_events = list(
        session.scalars(
            select(ContactEvent).where(
                ContactEvent.occurred_at >= period_start, ContactEvent.occurred_at <= period_end
            )
        )
    )
    messages_sent = sum(
        1
        for e in contact_events
        if e.event_type in (ContactEventType.INITIAL_SENT, ContactEventType.FOLLOWUP_SENT)
    )
    delivered_initial_messages = sum(
        1 for e in contact_events if e.event_type == ContactEventType.INITIAL_SENT
    )
    free_reports_delivered = sum(
        1 for e in contact_events if e.event_type == ContactEventType.REPORT_SENT
    )
    reported_prospect_ids = {
        e.prospect_id for e in contact_events if e.event_type == ContactEventType.REPORT_SENT
    }

    replies = list(
        session.scalars(
            select(Reply).where(Reply.occurred_at >= period_start, Reply.occurred_at <= period_end)
        )
    )
    human_replies = sum(1 for r in replies if r.reply_classification != ReplyClassification.AUTOMATED)
    human_reply_rate = (
        human_replies / delivered_initial_messages if delivered_initial_messages > 0 else None
    )

    prospects_reaching_paid_stage = 0
    if reported_prospect_ids:
        paid_replies = session.scalars(
            select(Reply).where(
                Reply.prospect_id.in_(reported_prospect_ids), Reply.occurred_at <= period_end
            )
        )
        paid_ids = {r.prospect_id for r in paid_replies if r.conversion_stage in PAID_CONVERSION_STAGES}
        prospects_reaching_paid_stage = len(paid_ids)
    report_to_paid_conversion = (
        prospects_reaching_paid_stage / free_reports_delivered if free_reports_delivered > 0 else None
    )

    mrr = _mrr_as_of(session, period_end.date())
    delivery_hours = _hours_by_category(
        session, period_start.date(), period_end.date(), TimeEntryCategory.DELIVERY
    )
    maintenance_hours = _hours_by_category(
        session, period_start.date(), period_end.date(), TimeEntryCategory.MAINTENANCE
    )
    delivery_maintenance_hours = delivery_hours + maintenance_hours
    acquisition_hours = _hours_by_category(
        session, period_start.date(), period_end.date(), TimeEntryCategory.ACQUISITION
    )
    build_hours = _hours_by_category(
        session, period_start.date(), period_end.date(), TimeEntryCategory.BUILD
    )
    mrr_per_delivery_hour = (
        mrr / Decimal(str(delivery_maintenance_hours)) if delivery_maintenance_hours > 0 else None
    )

    top_gap_rows = session.scalars(
        select(Gap).join(Scan, Scan.id == Gap.scan_id).where(
            Gap.rank == 0, Scan.finished_at >= period_start, Scan.finished_at <= period_end
        )
    )
    gap_counts = Counter(g.code.value for g in top_gap_rows)
    common_verified_top_gap = gap_counts.most_common(1)[0][0] if gap_counts else None

    failure_counts = Counter(
        r.failure_reason_code.value for r in replies if r.failure_reason_code is not None
    )
    top_failure_reason = failure_counts.most_common(1)[0][0] if failure_counts else None

    adjustment_flags: list[str] = []
    cumulative_reports, cumulative_paid = _cumulative_reports_and_conversion(session, period_end)
    if cumulative_reports >= REPORT_CONVERSION_REVIEW_THRESHOLD_COUNT:
        cumulative_conversion = cumulative_paid / cumulative_reports
        if cumulative_conversion < REPORT_CONVERSION_MIN_RATE:
            adjustment_flags.append(DIAGNOSE_REPORT_OR_PITCH_FLAG)

    return ReviewMetrics(
        period_start=period_start,
        period_end=period_end,
        prospects_scored=len(scanned_prospect_ids),
        messages_sent=messages_sent,
        delivered_initial_messages=delivered_initial_messages,
        human_replies=human_replies,
        human_reply_rate=human_reply_rate,
        free_reports_delivered=free_reports_delivered,
        prospects_reaching_paid_stage=prospects_reaching_paid_stage,
        report_to_paid_conversion=report_to_paid_conversion,
        mrr=mrr,
        delivery_maintenance_hours=delivery_maintenance_hours,
        mrr_per_delivery_hour=mrr_per_delivery_hour,
        acquisition_hours=acquisition_hours,
        build_hours=build_hours,
        common_verified_top_gap=common_verified_top_gap,
        top_failure_reason=top_failure_reason,
        adjustment_flags=adjustment_flags,
    )


def check_template_economics_declining(
    session: Session,
    *,
    current_period_start: datetime,
    current_period_end: datetime,
    previous_period_start: datetime,
    previous_period_end: datetime,
) -> tuple[bool, list[str]]:
    """Compare two periods for section 12's second adjustment flag.

    Returns (flagged, ranked_contributor_descriptions). Contributors are the
    clients/service modules with the largest increase in delivery+maintenance
    hours between the two periods, for triage when the flag fires.
    """
    from growthscore_ops.db.models import Client

    def _active_client_count(start, end) -> int:
        stmt = select(TimeEntry.client_id).where(
            TimeEntry.category.in_([TimeEntryCategory.DELIVERY, TimeEntryCategory.MAINTENANCE]),
            TimeEntry.work_date >= start.date(),
            TimeEntry.work_date <= end.date(),
            TimeEntry.client_id.is_not(None),
        )
        return len({row for row in session.scalars(stmt)})

    def _mrr_per_hour(start, end) -> Decimal | None:
        mrr = _mrr_as_of(session, end.date())
        hours = _hours_by_category(
            session, start.date(), end.date(), TimeEntryCategory.DELIVERY
        ) + _hours_by_category(session, start.date(), end.date(), TimeEntryCategory.MAINTENANCE)
        return mrr / Decimal(str(hours)) if hours > 0 else None

    def _hours_by_client(start, end) -> dict[str, float]:
        stmt = select(TimeEntry).where(
            TimeEntry.category.in_([TimeEntryCategory.DELIVERY, TimeEntryCategory.MAINTENANCE]),
            TimeEntry.work_date >= start.date(),
            TimeEntry.work_date <= end.date(),
            TimeEntry.client_id.is_not(None),
        )
        totals: dict[str, float] = {}
        for entry in session.scalars(stmt):
            totals[entry.client_id] = totals.get(entry.client_id, 0.0) + entry.hours
        return totals

    prev_clients = _active_client_count(previous_period_start, previous_period_end)
    curr_clients = _active_client_count(current_period_start, current_period_end)
    prev_rate = _mrr_per_hour(previous_period_start, previous_period_end)
    curr_rate = _mrr_per_hour(current_period_start, current_period_end)

    client_rising = curr_clients > prev_clients
    rate_flat_or_lower = (
        prev_rate is not None and curr_rate is not None and curr_rate <= prev_rate
    ) or (prev_rate is not None and curr_rate is None)

    if not (client_rising and rate_flat_or_lower):
        return False, []

    prev_hours = _hours_by_client(previous_period_start, previous_period_end)
    curr_hours = _hours_by_client(current_period_start, current_period_end)
    deltas = {
        client_id: curr_hours.get(client_id, 0.0) - prev_hours.get(client_id, 0.0)
        for client_id in set(prev_hours) | set(curr_hours)
    }
    ranked = sorted(deltas.items(), key=lambda kv: kv[1], reverse=True)

    client_names = {
        c.id: c.display_name for c in session.scalars(select(Client).where(Client.id.in_(deltas.keys())))
    } if deltas else {}
    descriptions = [
        f"{client_names.get(client_id, client_id)} (+{delta:.2f}h)"
        for client_id, delta in ranked
        if delta > 0
    ]
    return True, descriptions
