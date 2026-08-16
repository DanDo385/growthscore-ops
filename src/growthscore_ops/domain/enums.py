"""Canonical enumerations from docs/SYSTEM_SPEC.md section 2-3, 9."""

from enum import StrEnum


class VerificationStatus(StrEnum):
    VERIFIED_TRUE = "verified_true"
    VERIFIED_FALSE = "verified_false"
    PARTIAL = "partial"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"
    STALE = "stale"


class SourcePlatform(StrEnum):
    ETSY = "etsy"
    WHATNOT = "whatnot"
    EBAY = "ebay"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    OTHER = "other"


class ProspectStatus(StrEnum):
    DISCOVERED = "discovered"
    NEEDS_EVIDENCE = "needs_evidence"
    ELIGIBLE = "eligible"
    QUEUED = "queued"
    CONTACTED = "contacted"
    REPLIED = "replied"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    DISQUALIFIED = "disqualified"
    SUPPRESSED = "suppressed"
    STALE = "stale"


class Lane(StrEnum):
    UNASSIGNED = "unassigned"
    VOLUME = "volume"
    HIGH_INTENT = "high_intent"


class CollectionMethod(StrEnum):
    OFFICIAL_API = "official_api"
    AUTHORIZED_PUBLIC_FETCH = "authorized_public_fetch"
    MANUAL_OBSERVATION = "manual_observation"
    AUTHORIZED_MANUAL_TEST = "authorized_manual_test"
    IMPORT = "import"
    FIXTURE = "fixture"


class MomentumSignalType(StrEnum):
    SALES_COUNT = "sales_count"
    SALES_VELOCITY = "sales_velocity"
    FOLLOWER_COUNT = "follower_count"
    FOLLOWER_GROWTH = "follower_growth"
    REVIEW_COUNT = "review_count"
    REVIEW_VELOCITY = "review_velocity"
    ENGAGEMENT_RATE = "engagement_rate"
    OTHER = "other"


class ScanStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    BLOCKED = "blocked"
    FAILED = "failed"


class GapCode(StrEnum):
    NO_OWNED_WEBSITE = "NO_OWNED_WEBSITE"
    SEO_TITLE_GAP = "SEO_TITLE_GAP"
    SEO_META_DESCRIPTION_GAP = "SEO_META_DESCRIPTION_GAP"
    SEO_PRODUCT_COPY_GAP = "SEO_PRODUCT_COPY_GAP"
    SEO_PRODUCT_STRUCTURED_DATA_GAP = "SEO_PRODUCT_STRUCTURED_DATA_GAP"
    NO_EMAIL_CAPTURE = "NO_EMAIL_CAPTURE"
    GBP_MISSING_WHEN_RELEVANT = "GBP_MISSING_WHEN_RELEVANT"
    SLOW_RESPONSE_OBSERVED = "SLOW_RESPONSE_OBSERVED"


class GapSeverity(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class PublicationBlockerCode(StrEnum):
    OWNED_WEBSITE_UNKNOWN = "OWNED_WEBSITE_UNKNOWN"
    COVERAGE_BELOW_THRESHOLD = "COVERAGE_BELOW_THRESHOLD"
    GAP_MISSING_EVIDENCE = "GAP_MISSING_EVIDENCE"
    SCAN_STALE = "SCAN_STALE"
    NO_COMPLETED_SCAN = "NO_COMPLETED_SCAN"


class PriorityBlockerCode(StrEnum):
    MOMENTUM_NOT_COMPARABLE = "MOMENTUM_NOT_COMPARABLE"
    PUBLICATION_GATE_FAILED = "PUBLICATION_GATE_FAILED"
    NO_FIXABLE_GAP = "NO_FIXABLE_GAP"
    NO_CONTACT_ROUTE = "NO_CONTACT_ROUTE"
    SUPPRESSED = "SUPPRESSED"


class ContactEventType(StrEnum):
    INITIAL_SENT = "initial_sent"
    FOLLOWUP_SENT = "followup_sent"
    REPLY_RECEIVED = "reply_received"
    REPORT_SENT = "report_sent"
    CALL_BOOKED = "call_booked"
    PROPOSAL_SENT = "proposal_sent"
    WON = "won"
    LOST = "lost"
    SUPPRESSED = "suppressed"


class FollowUpSequenceDay(StrEnum):
    DAY_0 = "0"
    DAY_3 = "3"
    DAY_8 = "8"


class FollowUpStatus(StrEnum):
    PLANNED = "planned"
    DRAFTED = "drafted"
    APPROVED = "approved"
    SENT = "sent"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


class FollowUpCancelReason(StrEnum):
    REPLY_RECEIVED = "reply_received"
    SUPPRESSED = "suppressed"
    CONVERTED = "converted"
    OPT_OUT = "opt_out"
    MANUAL = "manual"


class ReplyClassification(StrEnum):
    POSITIVE = "positive"
    QUESTION = "question"
    NEUTRAL = "neutral"
    NOT_NOW = "not_now"
    NEGATIVE = "negative"
    OPT_OUT = "opt_out"
    WRONG_CONTACT = "wrong_contact"
    AUTOMATED = "automated"
    UNKNOWN = "unknown"


class ConversionStage(StrEnum):
    UNCONTACTED = "uncontacted"
    CONTACTED = "contacted"
    ENGAGED = "engaged"
    REPORT_DELIVERED = "report_delivered"
    DISCOVERY = "discovery"
    PROPOSAL = "proposal"
    PAID_SETUP = "paid_setup"
    ONGOING_OPS = "ongoing_ops"
    GROWTH = "growth"
    LOST = "lost"


PAID_CONVERSION_STAGES = frozenset(
    {
        ConversionStage.PAID_SETUP,
        ConversionStage.ONGOING_OPS,
        ConversionStage.GROWTH,
    }
)


class FailureReasonCode(StrEnum):
    NO_RESPONSE = "no_response"
    NOT_INTERESTED = "not_interested"
    PRICE_OBJECTION = "price_objection"
    BAD_TIMING = "bad_timing"
    WRONG_CONTACT = "wrong_contact"
    BUDGET_UNAVAILABLE = "budget_unavailable"
    COMPETITOR_CHOSEN = "competitor_chosen"
    SCOPE_MISMATCH = "scope_mismatch"
    OPT_OUT = "opt_out"
    OTHER = "other"
    UNKNOWN = "unknown"


class RevenueType(StrEnum):
    ONE_TIME = "one_time"
    RECURRING = "recurring"


class TimeEntryCategory(StrEnum):
    ACQUISITION = "acquisition"
    BUILD = "build"
    DELIVERY = "delivery"
    MAINTENANCE = "maintenance"


class EngagementStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    ENDED = "ended"


class EvidenceFieldName(StrEnum):
    """Canonical field_name values scoring reads from evidence rows."""

    OWNED_WEBSITE = "owned_website"
    SEO_TITLE = "seo_title"
    SEO_META_DESCRIPTION = "seo_meta_description"
    SEO_PRODUCT_COPY = "seo_product_copy"
    SEO_STRUCTURED_DATA = "seo_structured_data"
    EMAIL_CAPTURE = "email_capture"
    GBP_RELEVANT = "gbp_relevant"
    GBP_PRESENCE = "gbp_presence"
    RESPONSIVENESS = "responsiveness"


class JobType(StrEnum):
    SCORE_PENDING_PROSPECTS = "score_pending_prospects"
    GENERATE_FOLLOWUPS = "generate_followups"
    RECONCILE_FOLLOWUPS = "reconcile_followups"


class JobRunStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
