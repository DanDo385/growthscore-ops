"""SQLAlchemy 2.x models for every canonical entity in docs/SYSTEM_SPEC.md."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON as SAJSON
from sqlalchemy import Date, Float, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from growthscore_ops.db.base import (
    GUID,
    Base,
    TimestampMixin,
    UTCDateTime,
    UUIDPrimaryKeyMixin,
    new_uuid,
)
from growthscore_ops.domain.enums import (
    ContactEventType,
    ConversionStage,
    EngagementStatus,
    FailureReasonCode,
    FollowUpCancelReason,
    FollowUpStatus,
    GapCode,
    GapSeverity,
    JobRunStatus,
    JobType,
    Lane,
    MomentumSignalType,
    ProspectStatus,
    ReplyClassification,
    RevenueType,
    ScanStatus,
    SourcePlatform,
    TimeEntryCategory,
    VerificationStatus,
)


def _enum_column(enum_cls, **kwargs):
    """Store Python StrEnums as portable VARCHAR (no native Postgres CREATE TYPE)."""
    return mapped_column(SAEnum(enum_cls, native_enum=False, length=64, validate_strings=True), **kwargs)


class Prospect(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "prospects"

    source_platform: Mapped[SourcePlatform] = _enum_column(SourcePlatform, nullable=False)
    handle_or_shop_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[ProspectStatus] = _enum_column(
        ProspectStatus, nullable=False, default=ProspectStatus.DISCOVERED
    )
    lane: Mapped[Lane] = _enum_column(Lane, nullable=False, default=Lane.UNASSIGNED)
    last_scanned_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    owned_website_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    owned_website_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    gbp_relevant_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    gbp_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    seo_basics_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    email_capture_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    responsiveness_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False, default=VerificationStatus.UNKNOWN
    )
    response_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    growth_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    growth_score_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    evidence_coverage: Mapped[float | None] = mapped_column(Float, nullable=True)
    top_gaps: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)

    outreach_priority: Mapped[float | None] = mapped_column(Float, nullable=True)
    priority_version: Mapped[str | None] = mapped_column(String(32), nullable=True)

    evidence: Mapped[list["Evidence"]] = relationship(back_populates="prospect")
    momentum_observations: Mapped[list["MomentumObservation"]] = relationship(
        back_populates="prospect"
    )
    scans: Mapped[list["Scan"]] = relationship(back_populates="prospect")
    contact_events: Mapped[list["ContactEvent"]] = relationship(back_populates="prospect")
    follow_ups: Mapped[list["FollowUp"]] = relationship(back_populates="prospect")
    replies: Mapped[list["Reply"]] = relationship(back_populates="prospect")


class Evidence(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "evidence"

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    field_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    observed_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        SAJSON, nullable=True
    )
    verification_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False
    )
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    source_platform: Mapped[SourcePlatform | None] = _enum_column(SourcePlatform, nullable=True)
    collection_method: Mapped[str] = mapped_column(String(64), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    excerpt: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    collector_version: Mapped[str] = mapped_column(String(32), nullable=False)
    terms_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(String(500), nullable=True)

    prospect: Mapped[Prospect] = relationship(back_populates="evidence")


class MomentumObservation(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "momentum_observations"

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    platform: Mapped[SourcePlatform] = _enum_column(SourcePlatform, nullable=False)
    signal_type: Mapped[MomentumSignalType] = _enum_column(MomentumSignalType, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    window_start: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    window_end: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    is_velocity: Mapped[bool] = mapped_column(nullable=False, default=False)
    verification_status: Mapped[VerificationStatus] = _enum_column(
        VerificationStatus, nullable=False
    )
    evidence_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("evidence.id"), nullable=True
    )
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    prospect: Mapped[Prospect] = relationship(back_populates="momentum_observations")


class Scan(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "scans"

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    status: Mapped[ScanStatus] = _enum_column(ScanStatus, nullable=False)
    score_version: Mapped[str] = mapped_column(String(32), nullable=False)
    collector_versions: Mapped[dict] = mapped_column(SAJSON, nullable=False, default=dict)
    coverage: Mapped[float | None] = mapped_column(Float, nullable=True)
    growth_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blocker_codes: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)
    error_summary: Mapped[str | None] = mapped_column(String(500), nullable=True)

    prospect: Mapped[Prospect] = relationship(back_populates="scans")
    gaps: Mapped[list["Gap"]] = relationship(back_populates="scan")


class Gap(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "gaps"

    scan_id: Mapped[str] = mapped_column(GUID(), ForeignKey("scans.id"), nullable=False)
    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    code: Mapped[GapCode] = _enum_column(GapCode, nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    criterion_weight: Mapped[int] = mapped_column(Integer, nullable=False)
    severity: Mapped[GapSeverity] = _enum_column(GapSeverity, nullable=False)
    evidence_ids: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)
    observed_fact: Mapped[str] = mapped_column(String(500), nullable=False)
    mechanism_text_key: Mapped[str] = mapped_column(String(128), nullable=False)
    recommended_next_check: Mapped[str] = mapped_column(String(500), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)

    scan: Mapped[Scan] = relationship(back_populates="gaps")


class ContactEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "contact_events"

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    event_type: Mapped[ContactEventType] = _enum_column(ContactEventType, nullable=False)
    channel: Mapped[str] = mapped_column(String(64), nullable=False)
    template_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rendered_message_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    evidence_snapshot_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    growth_score_at_contact: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lane_at_contact: Mapped[Lane | None] = _enum_column(Lane, nullable=True)
    operator_approved_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    prospect: Mapped[Prospect] = relationship(back_populates="contact_events")


class FollowUp(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "follow_ups"
    __table_args__ = (
        UniqueConstraint(
            "prospect_id", "initial_contact_at", "sequence_day", name="uq_followup_cadence_slot"
        ),
    )

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    initial_contact_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    sequence_day: Mapped[int] = mapped_column(Integer, nullable=False)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    status: Mapped[FollowUpStatus] = _enum_column(
        FollowUpStatus, nullable=False, default=FollowUpStatus.PLANNED
    )
    cancel_reason: Mapped[FollowUpCancelReason | None] = _enum_column(
        FollowUpCancelReason, nullable=True
    )

    prospect: Mapped[Prospect] = relationship(back_populates="follow_ups")


class Reply(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "replies"

    prospect_id: Mapped[str] = mapped_column(GUID(), ForeignKey("prospects.id"), nullable=False)
    contact_event_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("contact_events.id"), nullable=True
    )
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    reply_classification: Mapped[ReplyClassification] = _enum_column(
        ReplyClassification, nullable=False
    )
    conversion_stage: Mapped[ConversionStage] = _enum_column(ConversionStage, nullable=False)
    failure_reason_code: Mapped[FailureReasonCode | None] = _enum_column(
        FailureReasonCode, nullable=True
    )
    failure_reason_note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    prospect: Mapped[Prospect] = relationship(back_populates="replies")


class Client(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "clients"

    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    prospect_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("prospects.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ServiceModule(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "service_modules"

    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    supported_configuration: Mapped[dict] = mapped_column(SAJSON, nullable=False, default=dict)
    prerequisites: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)
    standard_deliverables: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)
    excluded_work: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)
    expected_operator_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    verification_checklist: Mapped[list] = mapped_column(SAJSON, nullable=False, default=list)


class Engagement(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "engagements"

    client_id: Mapped[str] = mapped_column(GUID(), ForeignKey("clients.id"), nullable=False)
    service_module_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("service_modules.id"), nullable=False
    )
    status: Mapped[EngagementStatus] = _enum_column(
        EngagementStatus, nullable=False, default=EngagementStatus.ACTIVE
    )
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)


class InvoiceSummary(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "invoice_summaries"

    client_id: Mapped[str] = mapped_column(GUID(), ForeignKey("clients.id"), nullable=False)
    engagement_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("engagements.id"), nullable=True
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="issued")


class RevenueEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "revenue_events"

    client_id: Mapped[str] = mapped_column(GUID(), ForeignKey("clients.id"), nullable=False)
    engagement_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("engagements.id"), nullable=True
    )
    revenue_type: Mapped[RevenueType] = _enum_column(RevenueType, nullable=False)
    # One-time amount, or monthly recurring amount when revenue_type == recurring.
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    effective_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)


class TimeEntry(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "time_entries"

    client_id: Mapped[str | None] = mapped_column(GUID(), ForeignKey("clients.id"), nullable=True)
    service_module_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("service_modules.id"), nullable=True
    )
    engagement_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("engagements.id"), nullable=True
    )
    category: Mapped[TimeEntryCategory] = _enum_column(TimeEntryCategory, nullable=False)
    hours: Mapped[float] = mapped_column(Float, nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)


class JobRun(Base):
    __tablename__ = "job_runs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    job_type: Mapped[JobType] = _enum_column(JobType, nullable=False)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    status: Mapped[JobRunStatus] = _enum_column(JobRunStatus, nullable=False)
    cursor: Mapped[dict] = mapped_column(SAJSON, nullable=False, default=dict)
    items_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_summary: Mapped[str | None] = mapped_column(String(500), nullable=True)
