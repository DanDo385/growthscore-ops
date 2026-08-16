"""Pydantic v2 input and output models for service boundaries."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from growthscore_ops.domain.enums import (
    ContactEventType,
    ConversionStage,
    EngagementStatus,
    FailureReasonCode,
    GapCode,
    GapSeverity,
    Lane,
    MomentumSignalType,
    PriorityBlockerCode,
    PublicationBlockerCode,
    ReplyClassification,
    RevenueType,
    SourcePlatform,
    TimeEntryCategory,
    VerificationStatus,
)

# --- Inputs ------------------------------------------------------------------


class ProspectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_platform: SourcePlatform
    handle_or_shop_url: str
    display_name: str | None = None
    source_external_id: str | None = None


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    field_name: str
    observed_value: Any = None
    verification_status: VerificationStatus
    source_url: str | None = None
    source_platform: SourcePlatform | None = None
    collection_method: str
    observed_at: datetime
    expires_at: datetime | None = None
    excerpt: str | None = Field(default=None, max_length=500)
    content_hash: str | None = None
    collector_version: str = "fixture-0.1"
    terms_note: str | None = None
    error_code: str | None = None
    error_detail: str | None = Field(default=None, max_length=500)


class MomentumObservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    platform: SourcePlatform
    signal_type: MomentumSignalType
    value: float
    unit: str
    window_start: datetime | None = None
    window_end: datetime | None = None
    is_velocity: bool = False
    verification_status: VerificationStatus
    evidence_id: str | None = None
    observed_at: datetime


class ContactEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    occurred_at: datetime
    event_type: ContactEventType
    channel: str
    template_id: str | None = None
    rendered_message_hash: str | None = None
    evidence_snapshot_id: str | None = None
    operator_approved_by: str


class ReplyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    contact_event_id: str | None = None
    occurred_at: datetime
    reply_classification: ReplyClassification
    conversion_stage: ConversionStage
    failure_reason_code: FailureReasonCode | None = None
    failure_reason_note: str | None = Field(default=None, max_length=500)


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str
    prospect_id: str | None = None
    status: str = "active"


class ServiceModuleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    version: str
    name: str
    supported_configuration: dict = Field(default_factory=dict)
    prerequisites: list[str] = Field(default_factory=list)
    standard_deliverables: list[str] = Field(default_factory=list)
    excluded_work: list[str] = Field(default_factory=list)
    expected_operator_hours: float | None = None
    verification_checklist: list[str] = Field(default_factory=list)


class EngagementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    service_module_id: str
    status: EngagementStatus = EngagementStatus.ACTIVE
    started_at: datetime
    ended_at: datetime | None = None


class RevenueEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    engagement_id: str | None = None
    revenue_type: RevenueType
    amount: Decimal
    effective_start_date: date
    effective_end_date: date | None = None
    note: str | None = None


class TimeEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str | None = None
    service_module_id: str | None = None
    engagement_id: str | None = None
    category: TimeEntryCategory
    hours: float
    work_date: date
    note: str | None = None


# --- Scoring inputs ------------------------------------------------------------


class ResponsivenessInput(BaseModel):
    """Derived from the latest `responsiveness` evidence row, if any."""

    model_config = ConfigDict(extra="forbid")

    observed: bool = False
    response_time_minutes: int | None = None
    no_response_after_5_days: bool = False


class ScoringSnapshot(BaseModel):
    """Per-criterion verification statuses the growth score engine consumes.

    Built by the scoring service from stored evidence; kept separate from the
    Evidence table schema so the scoring engine has no ORM dependency.
    """

    model_config = ConfigDict(extra="forbid")

    owned_website_status: VerificationStatus = VerificationStatus.UNKNOWN
    seo_title_status: VerificationStatus = VerificationStatus.UNKNOWN
    seo_meta_description_status: VerificationStatus = VerificationStatus.UNKNOWN
    seo_product_copy_status: VerificationStatus = VerificationStatus.UNKNOWN
    seo_structured_data_status: VerificationStatus = VerificationStatus.UNKNOWN
    email_capture_status: VerificationStatus = VerificationStatus.UNKNOWN
    gbp_relevant_status: VerificationStatus = VerificationStatus.UNKNOWN
    gbp_status: VerificationStatus = VerificationStatus.UNKNOWN
    responsiveness: ResponsivenessInput = Field(default_factory=ResponsivenessInput)

    # field_name -> evidence id, used to attach evidence_ids to generated gaps
    evidence_ids_by_field: dict[str, list[str]] = Field(default_factory=dict)
    # field_name -> most recent observed_at, used for freshness gap tiebreaks
    observed_at_by_field: dict[str, datetime] = Field(default_factory=dict)


# --- Outputs ------------------------------------------------------------------


class ComponentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    criterion_weight: int
    status: VerificationStatus
    points_earned: float
    applicable: bool
    observed: bool


class GapResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: GapCode
    label: str
    criterion_weight: int
    severity: GapSeverity
    evidence_ids: list[str]
    observed_fact: str
    mechanism_text_key: str
    recommended_next_check: str


class ScoreResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    growth_score: int | None
    score_version: str
    components: list[ComponentResult]
    applicable_weight: int
    observed_weight: int
    evidence_coverage: float
    top_gaps: list[GapResult]
    publication_eligible: bool
    blocker_codes: list[PublicationBlockerCode]
    seo_basics_status: VerificationStatus
    responsiveness_status: VerificationStatus


class PriorityResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outreach_priority: float | None
    priority_version: str
    momentum_percentile: float | None
    gap_opportunity: float | None
    evidence_coverage_component: float | None
    observation_recency_component: float | None
    lane: Lane
    blocker_codes: list[PriorityBlockerCode]


class QueueRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    source_platform: SourcePlatform
    handle_or_shop_url: str
    lane: Lane
    growth_score: int | None
    evidence_coverage: float | None
    outreach_priority: float | None
    top_gaps: list[str]
    last_scanned_at: datetime | None
    blocker_codes: list[str]


class CrmDraftFollowUp(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence_day: int
    due_at: datetime
    status: str


class CrmDraftContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prospect_id: str
    handle_or_shop_url: str
    growth_score: int | None
    growth_score_version: str | None
    evidence_coverage: float | None
    top_gaps: list[GapResult]
    evidence_ids: list[str]
    template_variables: dict[str, Any]
    due_follow_ups: list[CrmDraftFollowUp]
    publication_eligible: bool


class ReviewMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period_start: datetime
    period_end: datetime
    prospects_scored: int
    messages_sent: int
    delivered_initial_messages: int
    human_replies: int
    human_reply_rate: float | None
    free_reports_delivered: int
    prospects_reaching_paid_stage: int
    report_to_paid_conversion: float | None
    mrr: Decimal
    delivery_maintenance_hours: float
    mrr_per_delivery_hour: Decimal | None
    acquisition_hours: float
    build_hours: float
    common_verified_top_gap: str | None
    top_failure_reason: str | None
    adjustment_flags: list[str]
