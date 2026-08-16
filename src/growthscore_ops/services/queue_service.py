"""Ranked outreach queue read service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from growthscore_ops.db.models import Prospect, Scan
from growthscore_ops.domain.enums import Lane
from growthscore_ops.domain.schemas import QueueRow


def _latest_scan(session: Session, prospect_id: str) -> Scan | None:
    stmt = (
        select(Scan)
        .where(Scan.prospect_id == prospect_id)
        .order_by(Scan.finished_at.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def ranked_queue(
    session: Session,
    *,
    lane: Lane | None = None,
    limit: int = 100,
) -> list[QueueRow]:
    stmt = select(Prospect)
    if lane is not None:
        stmt = stmt.where(Prospect.lane == lane)
    prospects = list(session.scalars(stmt))

    rows: list[QueueRow] = []
    for prospect in prospects:
        latest_scan = _latest_scan(session, prospect.id)
        blocker_codes = latest_scan.blocker_codes if latest_scan else ["NO_COMPLETED_SCAN"]
        rows.append(
            QueueRow(
                prospect_id=prospect.id,
                source_platform=prospect.source_platform,
                handle_or_shop_url=prospect.handle_or_shop_url,
                lane=prospect.lane,
                growth_score=prospect.growth_score,
                evidence_coverage=prospect.evidence_coverage,
                outreach_priority=prospect.outreach_priority,
                top_gaps=list(prospect.top_gaps or []),
                last_scanned_at=prospect.last_scanned_at,
                blocker_codes=blocker_codes,
            )
        )

    rows.sort(
        key=lambda r: (r.outreach_priority if r.outreach_priority is not None else -1.0),
        reverse=True,
    )
    return rows[:limit]
