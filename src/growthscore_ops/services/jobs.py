"""Restart-safe, idempotent, rate-bounded worker jobs (section 13).

Each tick runs inside one committed transaction: if the process dies before
commit, nothing partial is persisted and the next tick simply reprocesses the
same still-pending rows, so ticks are safe to retry after a crash. Each
sub-job also gets a JobRun ledger row for observability.
"""

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from growthscore_ops.config import Settings, get_settings
from growthscore_ops.db.base import utcnow
from growthscore_ops.db.models import ContactEvent, JobRun, Prospect
from growthscore_ops.domain.enums import (
    ContactEventType,
    JobRunStatus,
    JobType,
    ProspectStatus,
)
from growthscore_ops.services.crm import generate_followup_cadence
from growthscore_ops.services.priority_service import assign_lanes_and_persist
from growthscore_ops.services.scan_service import run_scan


@dataclass
class TickSummary:
    prospects_scored: int = 0
    priorities_recomputed: int = 0
    followups_reconciled: int = 0
    scored_prospect_ids: list[str] = field(default_factory=list)

    @property
    def total_work_items(self) -> int:
        return self.prospects_scored + self.followups_reconciled


def _open_job_run(session: Session, job_type: JobType, *, now: datetime) -> JobRun:
    job_run = JobRun(job_type=job_type, started_at=now, status=JobRunStatus.RUNNING)
    session.add(job_run)
    session.flush()
    return job_run


def _close_job_run(job_run: JobRun, *, now: datetime, items_processed: int) -> None:
    job_run.status = JobRunStatus.COMPLETED
    job_run.finished_at = now
    job_run.items_processed = items_processed


_PENDING_SCORE_STATUSES = (ProspectStatus.DISCOVERED, ProspectStatus.NEEDS_EVIDENCE)


def score_pending_prospects(
    session: Session, *, now: datetime, settings: Settings, limit: int
) -> list[str]:
    job_run = _open_job_run(session, JobType.SCORE_PENDING_PROSPECTS, now=now)
    stmt = (
        select(Prospect)
        .where(Prospect.status.in_(_PENDING_SCORE_STATUSES))
        .order_by(Prospect.created_at)
        .limit(limit)
    )
    prospects = list(session.scalars(stmt))
    scored_ids: list[str] = []
    for prospect in prospects:
        run_scan(session, prospect, now=now, settings=settings)
        scored_ids.append(prospect.id)
    _close_job_run(job_run, now=now, items_processed=len(scored_ids))
    return scored_ids


def refresh_priorities(session: Session, *, now: datetime, settings: Settings) -> int:
    stmt = select(Prospect).where(Prospect.growth_score.is_not(None))
    prospects = list(session.scalars(stmt))
    if not prospects:
        return 0
    assign_lanes_and_persist(session, prospects, now=now, settings=settings)
    return len(prospects)


def reconcile_followups(session: Session, *, now: datetime) -> int:
    """Safety net: ensure every initial_sent contact event has its day 0/3/8 rows.

    `record_contact_event` already creates these at send time; this recovers
    from a crash between that write and the original commit.
    """
    job_run = _open_job_run(session, JobType.RECONCILE_FOLLOWUPS, now=now)
    stmt = select(ContactEvent).where(ContactEvent.event_type == ContactEventType.INITIAL_SENT)
    reconciled = 0
    for event in session.scalars(stmt):
        prospect = session.get(Prospect, event.prospect_id)
        if prospect is None:
            continue
        before = len(
            generate_followup_cadence(session, prospect, initial_contact_at=event.occurred_at)
        )
        reconciled += before
    _close_job_run(job_run, now=now, items_processed=reconciled)
    return reconciled


def run_tick(
    session: Session, *, now: datetime | None = None, settings: Settings | None = None, batch_size: int | None = None
) -> TickSummary:
    now = now or utcnow()
    settings = settings or get_settings()
    batch_size = batch_size or settings.worker_batch_size

    scored_ids = score_pending_prospects(session, now=now, settings=settings, limit=batch_size)
    priorities_recomputed = refresh_priorities(session, now=now, settings=settings)
    followups_reconciled = reconcile_followups(session, now=now)

    return TickSummary(
        prospects_scored=len(scored_ids),
        priorities_recomputed=priorities_recomputed,
        followups_reconciled=followups_reconciled,
        scored_prospect_ids=scored_ids,
    )


def run_bounded_loop(
    session_factory: sessionmaker[Session],
    *,
    max_ticks: int,
    now: datetime | None = None,
    settings: Settings | None = None,
    batch_size: int | None = None,
) -> list[TickSummary]:
    """Run up to `max_ticks` ticks, stopping early once a tick finds no work."""
    now = now or utcnow()
    settings = settings or get_settings()
    summaries: list[TickSummary] = []
    for _ in range(max_ticks):
        session = session_factory()
        try:
            summary = run_tick(session, now=now, settings=settings, batch_size=batch_size)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
        summaries.append(summary)
        if summary.prospects_scored == 0:
            break
    return summaries
