"""Report input contracts for the Growth Score report renderer.

Mirrors the prospect, evidence, and gap contracts in docs/SYSTEM_SPEC.md
sections 3 and 10. Implemented with stdlib dataclasses (no pydantic
dependency) so the renderer has zero third-party or network dependencies.
The shape is Pydantic-compatible: flat, JSON-typed fields, explicit
validation in ``from_dict``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# docs/SYSTEM_SPEC.md section 2: required states wherever evidence can be
# absent or inapplicable.
REQUIRED_STATES = frozenset(
    {"verified_true", "verified_false", "partial", "unknown", "not_applicable", "stale"}
)

# docs/SYSTEM_SPEC.md section 3: prospect.source_platform.
SOURCE_PLATFORMS = frozenset({"etsy", "whatnot", "ebay", "instagram", "tiktok", "other"})

# docs/SYSTEM_SPEC.md section 3: gap.code canonical list.
CANONICAL_GAP_CODES = frozenset(
    {
        "NO_OWNED_WEBSITE",
        "SEO_TITLE_GAP",
        "SEO_META_DESCRIPTION_GAP",
        "SEO_PRODUCT_COPY_GAP",
        "SEO_PRODUCT_STRUCTURED_DATA_GAP",
        "NO_EMAIL_CAPTURE",
        "GBP_MISSING_WHEN_RELEVANT",
        "SLOW_RESPONSE_OBSERVED",
    }
)

MAX_GAPS = 4

# Canonical gap code -> the evidence field_name it is derived from (matches
# growthscore_ops.domain.enums.EvidenceFieldName values). Used defensively
# by the renderer to catch a gap and an "unknown" note referring to the same
# underlying criterion, which would mean an unknown was presented as a
# verified absence somewhere upstream.
GAP_CODE_FIELD_NAMES = {
    "NO_OWNED_WEBSITE": "owned_website",
    "SEO_TITLE_GAP": "seo_title",
    "SEO_META_DESCRIPTION_GAP": "seo_meta_description",
    "SEO_PRODUCT_COPY_GAP": "seo_product_copy",
    "SEO_PRODUCT_STRUCTURED_DATA_GAP": "seo_structured_data",
    "NO_EMAIL_CAPTURE": "email_capture",
    "GBP_MISSING_WHEN_RELEVANT": "gbp_presence",
    "SLOW_RESPONSE_OBSERVED": "responsiveness",
}

# Used for prospect_id, scan_id, and evidence_id: safe for filenames and
# never derived from raw untrusted shop text.
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class SnapshotValidationError(ValueError):
    """Raised when a report input snapshot fails contract validation."""


def _require_safe_id(value, field_name):
    if not isinstance(value, str) or not _SAFE_ID_RE.match(value):
        raise SnapshotValidationError(
            f"{field_name} must be a 1-64 char string of [A-Za-z0-9_-], got {value!r}"
        )
    return value


def _require_str(value, field_name, allow_empty=False):
    if not isinstance(value, str):
        raise SnapshotValidationError(f"{field_name} must be a string, got {type(value).__name__}")
    if not allow_empty and not value.strip():
        raise SnapshotValidationError(f"{field_name} must not be empty")
    return value


def _optional_str(value, field_name):
    if value is None:
        return None
    return _require_str(value, field_name, allow_empty=True)


@dataclass(frozen=True)
class EvidenceRef:
    """Pointer to a stored evidence row (docs/SYSTEM_SPEC.md section 3)."""

    evidence_id: str
    url: str | None = None

    @staticmethod
    def from_dict(data: dict) -> EvidenceRef:
        if not isinstance(data, dict):
            raise SnapshotValidationError("evidence entry must be an object")
        evidence_id = _require_safe_id(data.get("evidence_id"), "evidence.evidence_id")
        url = _optional_str(data.get("url"), "evidence.url")
        return EvidenceRef(evidence_id=evidence_id, url=url)


@dataclass(frozen=True)
class GapEntry:
    """One verified gap with its evidence.

    ``code`` indexes directly into the approved language pack's ``gaps``
    block (see language.py) -- there is no separate mechanism/next-step key
    indirection. Every canonical gap code has exactly one approved language
    entry, so the code itself is the language lookup key.
    """

    code: str
    observed_fact: str
    evidence: tuple[EvidenceRef, ...]

    @staticmethod
    def from_dict(data: dict) -> GapEntry:
        if not isinstance(data, dict):
            raise SnapshotValidationError("gap entry must be an object")
        code = _require_str(data.get("code"), "gap.code")
        if code not in CANONICAL_GAP_CODES:
            raise SnapshotValidationError(
                f"gap.code must be one of {sorted(CANONICAL_GAP_CODES)}, got {code!r}"
            )
        observed_fact = _require_str(data.get("observed_fact"), "gap.observed_fact")
        raw_evidence = data.get("evidence") or []
        if not isinstance(raw_evidence, list):
            raise SnapshotValidationError("gap.evidence must be a list")
        evidence = tuple(EvidenceRef.from_dict(e) for e in raw_evidence)
        return GapEntry(
            code=code,
            observed_fact=observed_fact,
            evidence=evidence,
        )


@dataclass(frozen=True)
class UnknownItem:
    field_name: str
    note: str | None = None

    @staticmethod
    def from_dict(data: dict) -> UnknownItem:
        if not isinstance(data, dict):
            raise SnapshotValidationError("unknown entry must be an object")
        return UnknownItem(
            field_name=_require_str(data.get("field_name"), "unknown.field_name"),
            note=_optional_str(data.get("note"), "unknown.note"),
        )


@dataclass(frozen=True)
class BlockerItem:
    code: str
    detail: str | None = None

    @staticmethod
    def from_dict(data: dict) -> BlockerItem:
        if not isinstance(data, dict):
            raise SnapshotValidationError("blocker entry must be an object")
        return BlockerItem(
            code=_require_str(data.get("code"), "blocker.code"),
            detail=_optional_str(data.get("detail"), "blocker.detail"),
        )


@dataclass(frozen=True)
class ProspectReportSnapshot:
    """Report renderer input (docs/SYSTEM_SPEC.md section 10)."""

    prospect_id: str
    scan_id: str
    display_name: str | None
    source_platform: str
    growth_score: int | None
    score_version: str
    scan_timestamp: str
    evidence_coverage: float | None
    publication_eligible: bool
    website_status: str
    gaps: tuple[GapEntry, ...] = field(default_factory=tuple)
    unknowns: tuple[UnknownItem, ...] = field(default_factory=tuple)
    blockers: tuple[BlockerItem, ...] = field(default_factory=tuple)

    @staticmethod
    def from_dict(data: dict) -> ProspectReportSnapshot:
        if not isinstance(data, dict):
            raise SnapshotValidationError("snapshot must be an object")

        prospect_id = _require_safe_id(data.get("prospect_id"), "prospect_id")
        scan_id = _require_safe_id(data.get("scan_id"), "scan_id")
        display_name = _optional_str(data.get("display_name"), "display_name")

        source_platform = _require_str(data.get("source_platform"), "source_platform")
        if source_platform not in SOURCE_PLATFORMS:
            raise SnapshotValidationError(
                f"source_platform must be one of {sorted(SOURCE_PLATFORMS)}, got {source_platform!r}"
            )

        growth_score = data.get("growth_score")
        if growth_score is not None:
            if not isinstance(growth_score, int) or isinstance(growth_score, bool) or not (0 <= growth_score <= 100):
                raise SnapshotValidationError("growth_score must be an integer 0-100 or null")

        score_version = _require_str(data.get("score_version"), "score_version")
        scan_timestamp = _require_str(data.get("scan_timestamp"), "scan_timestamp")

        evidence_coverage = data.get("evidence_coverage")
        if evidence_coverage is not None:
            if not isinstance(evidence_coverage, (int, float)) or isinstance(evidence_coverage, bool) or not (
                0.0 <= float(evidence_coverage) <= 1.0
            ):
                raise SnapshotValidationError("evidence_coverage must be a number 0-1 or null")
            evidence_coverage = float(evidence_coverage)

        publication_eligible = data.get("publication_eligible")
        if not isinstance(publication_eligible, bool):
            raise SnapshotValidationError("publication_eligible must be a boolean")

        website_status = _require_str(data.get("website_status"), "website_status")
        if website_status not in REQUIRED_STATES:
            raise SnapshotValidationError(
                f"website_status must be one of {sorted(REQUIRED_STATES)}, got {website_status!r}"
            )

        raw_gaps = data.get("gaps") or []
        if not isinstance(raw_gaps, list):
            raise SnapshotValidationError("gaps must be a list")
        if len(raw_gaps) > MAX_GAPS:
            raise SnapshotValidationError(f"gaps must contain at most {MAX_GAPS} entries, got {len(raw_gaps)}")
        gaps = tuple(GapEntry.from_dict(g) for g in raw_gaps)

        raw_unknowns = data.get("unknowns") or []
        if not isinstance(raw_unknowns, list):
            raise SnapshotValidationError("unknowns must be a list")
        unknowns = tuple(UnknownItem.from_dict(u) for u in raw_unknowns)

        raw_blockers = data.get("blockers") or []
        if not isinstance(raw_blockers, list):
            raise SnapshotValidationError("blockers must be a list")
        blockers = tuple(BlockerItem.from_dict(b) for b in raw_blockers)

        return ProspectReportSnapshot(
            prospect_id=prospect_id,
            scan_id=scan_id,
            display_name=display_name,
            source_platform=source_platform,
            growth_score=growth_score,
            score_version=score_version,
            scan_timestamp=scan_timestamp,
            evidence_coverage=evidence_coverage,
            publication_eligible=publication_eligible,
            website_status=website_status,
            gaps=gaps,
            unknowns=unknowns,
            blockers=blockers,
        )

    def to_dict(self) -> dict:
        return {
            "prospect_id": self.prospect_id,
            "scan_id": self.scan_id,
            "display_name": self.display_name,
            "source_platform": self.source_platform,
            "growth_score": self.growth_score,
            "score_version": self.score_version,
            "scan_timestamp": self.scan_timestamp,
            "evidence_coverage": self.evidence_coverage,
            "publication_eligible": self.publication_eligible,
            "website_status": self.website_status,
            "gaps": [
                {
                    "code": g.code,
                    "observed_fact": g.observed_fact,
                    "evidence": [{"evidence_id": e.evidence_id, "url": e.url} for e in g.evidence],
                }
                for g in self.gaps
            ],
            "unknowns": [{"field_name": u.field_name, "note": u.note} for u in self.unknowns],
            "blockers": [{"code": b.code, "detail": b.detail} for b in self.blockers],
        }
