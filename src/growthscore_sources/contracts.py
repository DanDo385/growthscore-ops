"""Shared protocol/model boundary for the sources lane.

This module is a *local* re-statement of the entity fields defined in
``docs/SYSTEM_SPEC.md`` sections 3 and 7. It intentionally does not import or
depend on a core-lane database package, which does not exist in this
worktree yet. Field names and enum values are kept identical to the spec so
the core lane can reconcile/replace these types with real ORM models without
changing adapter or footprint-analysis call sites.

Do not add fields here that the spec does not define. Do not add a database
layer, migrations, or persistence of any kind in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class VerificationStatus(str, Enum):
    VERIFIED_TRUE = "verified_true"
    VERIFIED_FALSE = "verified_false"
    PARTIAL = "partial"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"
    STALE = "stale"


class SourcePlatform(str, Enum):
    ETSY = "etsy"
    WHATNOT = "whatnot"
    EBAY = "ebay"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    OTHER = "other"


class CollectionMethod(str, Enum):
    OFFICIAL_API = "official_api"
    AUTHORIZED_PUBLIC_FETCH = "authorized_public_fetch"
    MANUAL_OBSERVATION = "manual_observation"
    AUTHORIZED_MANUAL_TEST = "authorized_manual_test"
    IMPORT = "import"
    FIXTURE = "fixture"


class SignalType(str, Enum):
    SALES_COUNT = "sales_count"
    SALES_VELOCITY = "sales_velocity"
    FOLLOWER_COUNT = "follower_count"
    FOLLOWER_GROWTH = "follower_growth"
    REVIEW_COUNT = "review_count"
    REVIEW_VELOCITY = "review_velocity"
    ENGAGEMENT_RATE = "engagement_rate"
    OTHER = "other"


class AdapterMode(str, Enum):
    FIXTURE = "fixture"
    MANUAL_IMPORT = "manual_import"
    OFFICIAL_API = "official_api"


# Structured blocker codes. AUTHORIZED_SOURCE_UNAVAILABLE is the only code
# the spec names explicitly; the others are local refinements an adapter may
# use internally, always alongside (never instead of) the spec code where
# the spec code applies.
AUTHORIZED_SOURCE_UNAVAILABLE = "AUTHORIZED_SOURCE_UNAVAILABLE"


@dataclass(frozen=True)
class ProspectIdentity:
    """Local restatement of the prospect identity fields relevant to a source
    adapter or footprint analysis. Does not include CRM/scoring fields
    (status, lane, growth_score, ...) which belong to the core lane.
    """

    source_platform: SourcePlatform
    handle_or_shop_url: str
    display_name: str | None = None
    source_external_id: str | None = None


@dataclass(frozen=True)
class Evidence:
    """Local restatement of the ``evidence`` entity (spec section 3).

    ``id`` and ``prospect_id`` are left as opaque strings/None rather than
    UUID/foreign-key types tied to a database, since this lane does not own
    persistence. The core lane is expected to assign real UUIDs and
    ``prospect_id`` values when it stores these records.
    """

    field_name: str
    observed_value: Any
    verification_status: VerificationStatus
    source_url: str | None
    source_platform: SourcePlatform
    collection_method: CollectionMethod
    observed_at: str
    id: str | None = None
    prospect_id: str | None = None
    expires_at: str | None = None
    excerpt: str | None = None
    content_hash: str | None = None
    collector_version: str = "0.1.0"
    terms_note: str | None = None
    error_code: str | None = None
    error_detail: str | None = None


@dataclass(frozen=True)
class MomentumObservation:
    """Local restatement of the ``momentum_observation`` entity (spec section 3)."""

    platform: SourcePlatform
    signal_type: SignalType
    value: float
    unit: str
    is_velocity: bool
    verification_status: VerificationStatus
    observed_at: str
    window_start: str | None = None
    window_end: str | None = None
    evidence_id: str | None = None
    id: str | None = None
    prospect_id: str | None = None

    def __post_init__(self) -> None:
        if self.window_start is None and self.window_end is None and self.is_velocity:
            raise ValueError(
                "is_velocity=True requires window_start/window_end or an "
                "explicit documented windowed metric; a bare point-in-time "
                "count must set is_velocity=False"
            )


@dataclass(frozen=True)
class Blocker:
    """Structured blocker per spec section 7."""

    code: str
    message: str
    recommended_alternative: str
    collection_method_attempted: CollectionMethod | None = None
    doc_url: str | None = None


def authorized_source_unavailable(
    *,
    message: str,
    recommended_alternative: str,
    collection_method_attempted: CollectionMethod | None = None,
    doc_url: str | None = None,
) -> Blocker:
    """Build the spec-mandated AUTHORIZED_SOURCE_UNAVAILABLE blocker."""

    return Blocker(
        code=AUTHORIZED_SOURCE_UNAVAILABLE,
        message=message,
        recommended_alternative=recommended_alternative,
        collection_method_attempted=collection_method_attempted,
        doc_url=doc_url,
    )


@dataclass(frozen=True)
class CapabilityDeclaration:
    """Explicit official-API capability declaration for a platform module.

    ``status`` is one of "UNVERIFIED" (behavior/scopes not confirmed against
    live documentation from within this repository) or "NOT_PUBLICLY_AVAILABLE"
    (no public API exists per current research). It is never "VERIFIED" for a
    network client this lane does not implement.
    """

    platform: SourcePlatform
    status: str
    doc_url: str | None
    note: str


@dataclass
class AdapterResult:
    """Return value of every platform adapter call, regardless of mode."""

    mode: AdapterMode
    prospect_identity: ProspectIdentity | None
    evidence: list = field(default_factory=list)
    momentum_observations: list = field(default_factory=list)
    blockers: list = field(default_factory=list)
    source_policy_note: str = ""
    capability_declaration: CapabilityDeclaration | None = None
