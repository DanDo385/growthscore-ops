"""Client, service module, engagement, revenue, and time-entry record-keeping.

Section 9 "commercial records": no bookkeeping ledger, just the records
review-metrics aggregation needs (section 12).
"""

from sqlalchemy.orm import Session

from growthscore_ops.db.models import Client, Engagement, RevenueEvent, ServiceModule, TimeEntry
from growthscore_ops.domain.schemas import (
    ClientCreate,
    EngagementCreate,
    RevenueEventCreate,
    ServiceModuleCreate,
    TimeEntryCreate,
)


def create_client(session: Session, data: ClientCreate) -> Client:
    client = Client(display_name=data.display_name, prospect_id=data.prospect_id, status=data.status)
    session.add(client)
    session.flush()
    return client


def create_service_module(session: Session, data: ServiceModuleCreate) -> ServiceModule:
    module = ServiceModule(
        code=data.code,
        version=data.version,
        name=data.name,
        supported_configuration=data.supported_configuration,
        prerequisites=data.prerequisites,
        standard_deliverables=data.standard_deliverables,
        excluded_work=data.excluded_work,
        expected_operator_hours=data.expected_operator_hours,
        verification_checklist=data.verification_checklist,
    )
    session.add(module)
    session.flush()
    return module


def create_engagement(session: Session, data: EngagementCreate) -> Engagement:
    engagement = Engagement(
        client_id=data.client_id,
        service_module_id=data.service_module_id,
        status=data.status,
        started_at=data.started_at,
        ended_at=data.ended_at,
    )
    session.add(engagement)
    session.flush()
    return engagement


def record_revenue_event(session: Session, data: RevenueEventCreate) -> RevenueEvent:
    event = RevenueEvent(
        client_id=data.client_id,
        engagement_id=data.engagement_id,
        revenue_type=data.revenue_type,
        amount=data.amount,
        effective_start_date=data.effective_start_date,
        effective_end_date=data.effective_end_date,
        note=data.note,
    )
    session.add(event)
    session.flush()
    return event


def record_time_entry(session: Session, data: TimeEntryCreate) -> TimeEntry:
    entry = TimeEntry(
        client_id=data.client_id,
        service_module_id=data.service_module_id,
        engagement_id=data.engagement_id,
        category=data.category,
        hours=data.hours,
        work_date=data.work_date,
        note=data.note,
    )
    session.add(entry)
    session.flush()
    return entry
