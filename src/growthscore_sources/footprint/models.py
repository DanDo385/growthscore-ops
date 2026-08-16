"""Local models for the reverse-footprint contract (SYSTEM_SPEC.md section 8)."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..contracts import ProspectIdentity, VerificationStatus


@dataclass(frozen=True)
class CandidateDomain:
    domain: str
    url: str
    confidence: float
    reason: str
    evidence_id: str | None = None


@dataclass(frozen=True)
class FetchOutcome:
    url: str
    outcome: str  # "fetched" | "blocked" | "error" | "unsafe" | "policy_denied"
    http_status: int | None
    error_code: str | None
    fetched_at: str
    content_type: str | None = None
    truncated: bool = False


@dataclass(frozen=True)
class PageObservation:
    url: str
    fetch_outcome: FetchOutcome
    title: str | None = None
    meta_description: str | None = None
    canonical_url: str | None = None


@dataclass(frozen=True)
class ProductCopyHeuristicResult:
    url: str
    status: VerificationStatus
    has_descriptive_copy: bool | None
    reasons: tuple = ()


@dataclass(frozen=True)
class JsonLdProductResult:
    url: str
    found: bool
    valid: bool | None
    key_fields: dict = field(default_factory=dict)
    reasons: tuple = ()


@dataclass(frozen=True)
class EmailCaptureObservation:
    status: VerificationStatus
    has_form: bool | None
    has_marketing_disclosure: bool | None
    sample_url: str | None = None
    reasons: tuple = ()


@dataclass(frozen=True)
class LocalRelevanceObservation:
    status: VerificationStatus
    matched_signals: tuple = ()
    reasons: tuple = ()


@dataclass(frozen=True)
class GBPObservation:
    status: VerificationStatus
    source: str | None  # "authorized_provider" | "manual_observation" | None
    note: str = ""


@dataclass(frozen=True)
class SelectedOwnedWebsite:
    status: VerificationStatus
    url: str | None
    candidate: CandidateDomain | None
    reasons: tuple = ()


@dataclass
class ReverseFootprintInput:
    prospect_identity: ProspectIdentity
    source_profile_url: str
    source_evidence: list = field(default_factory=list)  # list[Evidence]
    candidate_website_urls: list = field(default_factory=list)  # list[str], explicit links only
    gbp_observation: GBPObservation | None = None


@dataclass
class ReverseFootprintOutput:
    candidate_domains: list = field(default_factory=list)  # list[CandidateDomain]
    selected_owned_website: SelectedOwnedWebsite | None = None
    fetch_outcomes: list = field(default_factory=list)  # list[FetchOutcome]
    page_observations: list = field(default_factory=list)  # list[PageObservation]
    product_copy_results: list = field(default_factory=list)  # list[ProductCopyHeuristicResult]
    json_ld_results: list = field(default_factory=list)  # list[JsonLdProductResult]
    email_capture: EmailCaptureObservation | None = None
    local_relevance: LocalRelevanceObservation | None = None
    gbp: GBPObservation | None = None
    blockers: list = field(default_factory=list)  # list[Blocker]
    evidence: list = field(default_factory=list)  # list[Evidence]
    freshness: str | None = None
