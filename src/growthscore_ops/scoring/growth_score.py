"""Growth Score v0.1 engine (docs/SYSTEM_SPEC.md section 4-5).

Pure function of a `ScoringSnapshot` -> `ScoreResult`. No ORM or I/O here so the
scoring math itself is directly unit-testable without a database.
"""

from growthscore_ops.domain.enums import (
    GapCode,
    GapSeverity,
    PublicationBlockerCode,
    VerificationStatus,
)
from growthscore_ops.domain.schemas import ComponentResult, GapResult, ScoreResult, ScoringSnapshot

SCORE_VERSION = "growth_score_v0.1"

WEIGHT_OWNED_WEBSITE = 30
WEIGHT_SEO_TITLE = 7
WEIGHT_SEO_META_DESCRIPTION = 5
WEIGHT_SEO_PRODUCT_COPY = 6
WEIGHT_SEO_STRUCTURED_DATA = 7
WEIGHT_EMAIL_CAPTURE = 20
WEIGHT_GBP = 15
WEIGHT_RESPONSIVENESS = 10

TOTAL_WEIGHT = (
    WEIGHT_OWNED_WEBSITE
    + WEIGHT_SEO_TITLE
    + WEIGHT_SEO_META_DESCRIPTION
    + WEIGHT_SEO_PRODUCT_COPY
    + WEIGHT_SEO_STRUCTURED_DATA
    + WEIGHT_EMAIL_CAPTURE
    + WEIGHT_GBP
    + WEIGHT_RESPONSIVENESS
)
assert TOTAL_WEIGHT == 100

PUBLICATION_MIN_COVERAGE_DEFAULT = 0.70

_GAP_META = {
    GapCode.NO_OWNED_WEBSITE: (
        "No owned website",
        "no_owned_website",
        "Confirm whether the seller controls a domain outside the marketplace/social profile.",
    ),
    GapCode.SEO_TITLE_GAP: (
        "Missing page-specific titles",
        "seo_title_gap",
        "Re-sample product/landing pages for unique, descriptive title elements.",
    ),
    GapCode.SEO_META_DESCRIPTION_GAP: (
        "Missing meta descriptions",
        "seo_meta_description_gap",
        "Re-sample product/landing pages for unique meta descriptions.",
    ),
    GapCode.SEO_PRODUCT_COPY_GAP: (
        "Placeholder or thin product copy",
        "seo_product_copy_gap",
        "Re-sample product pages for descriptive, non-placeholder copy.",
    ),
    GapCode.SEO_PRODUCT_STRUCTURED_DATA_GAP: (
        "Missing Product structured data",
        "seo_product_structured_data_gap",
        "Re-sample product pages for valid Product JSON-LD.",
    ),
    GapCode.NO_EMAIL_CAPTURE: (
        "No functional email capture",
        "no_email_capture",
        "Re-check primary pages and footer for a working signup form with marketing disclosure.",
    ),
    GapCode.GBP_MISSING_WHEN_RELEVANT: (
        "Google Business Profile missing",
        "gbp_missing_when_relevant",
        "Re-check GBP presence through an authorized source or manual observation.",
    ),
    GapCode.SLOW_RESPONSE_OBSERVED: (
        "Slow or absent response",
        "slow_response_observed",
        "Re-run an authorized manual response-time observation.",
    ),
}


def _component(
    name: str,
    weight: int,
    status: VerificationStatus,
    points_earned: float,
    applicable: bool,
    observed: bool,
) -> ComponentResult:
    return ComponentResult(
        name=name,
        criterion_weight=weight,
        status=status,
        points_earned=points_earned,
        applicable=applicable,
        observed=observed,
    )


def _score_owned_website(snapshot: ScoringSnapshot) -> ComponentResult:
    status = snapshot.owned_website_status
    if status == VerificationStatus.VERIFIED_TRUE:
        return _component("owned_website", WEIGHT_OWNED_WEBSITE, status, WEIGHT_OWNED_WEBSITE, True, True)
    if status == VerificationStatus.VERIFIED_FALSE:
        return _component("owned_website", WEIGHT_OWNED_WEBSITE, status, 0, True, True)
    # unknown or stale: mandatory field, excluded from observed denominator, blocks publication
    return _component("owned_website", WEIGHT_OWNED_WEBSITE, VerificationStatus.UNKNOWN, 0, True, False)


def _score_seo_leaf(name: str, weight: int, website: ComponentResult, leaf_status: VerificationStatus) -> ComponentResult:
    if website.status == VerificationStatus.VERIFIED_TRUE:
        if leaf_status == VerificationStatus.VERIFIED_TRUE:
            return _component(name, weight, leaf_status, weight, True, True)
        if leaf_status == VerificationStatus.VERIFIED_FALSE:
            return _component(name, weight, leaf_status, 0, True, True)
        return _component(name, weight, VerificationStatus.UNKNOWN, 0, True, False)
    if website.status == VerificationStatus.VERIFIED_FALSE:
        # No site exists: SEO is a definite 0, not a separate unknown/unverifiable state.
        return _component(name, weight, VerificationStatus.VERIFIED_FALSE, 0, True, True)
    # Website status itself unknown: SEO cannot be verified either way.
    return _component(name, weight, VerificationStatus.UNKNOWN, 0, True, False)


def _score_email_capture(snapshot: ScoringSnapshot) -> ComponentResult:
    status = snapshot.email_capture_status
    if status == VerificationStatus.VERIFIED_TRUE:
        return _component("email_capture", WEIGHT_EMAIL_CAPTURE, status, WEIGHT_EMAIL_CAPTURE, True, True)
    if status == VerificationStatus.PARTIAL:
        return _component("email_capture", WEIGHT_EMAIL_CAPTURE, status, 10, True, True)
    if status == VerificationStatus.VERIFIED_FALSE:
        return _component("email_capture", WEIGHT_EMAIL_CAPTURE, status, 0, True, True)
    return _component("email_capture", WEIGHT_EMAIL_CAPTURE, VerificationStatus.UNKNOWN, 0, True, False)


def _score_gbp(snapshot: ScoringSnapshot) -> ComponentResult:
    relevant = snapshot.gbp_relevant_status
    if relevant == VerificationStatus.VERIFIED_FALSE:
        return _component("gbp", WEIGHT_GBP, VerificationStatus.NOT_APPLICABLE, 0, False, False)
    if relevant == VerificationStatus.VERIFIED_TRUE:
        gbp = snapshot.gbp_status
        if gbp == VerificationStatus.VERIFIED_TRUE:
            return _component("gbp", WEIGHT_GBP, gbp, WEIGHT_GBP, True, True)
        if gbp == VerificationStatus.VERIFIED_FALSE:
            return _component("gbp", WEIGHT_GBP, gbp, 0, True, True)
        return _component("gbp", WEIGHT_GBP, VerificationStatus.UNKNOWN, 0, True, False)
    # Relevance itself unknown: never described as missing, excluded from observed.
    return _component("gbp", WEIGHT_GBP, VerificationStatus.UNKNOWN, 0, True, False)


_RESPONSIVENESS_BANDS = (
    # (max_minutes_inclusive, points, status)
    (60, 10, VerificationStatus.VERIFIED_TRUE),
    (24 * 60, 8, VerificationStatus.PARTIAL),
    (48 * 60, 5, VerificationStatus.PARTIAL),
)


def _score_responsiveness(snapshot: ScoringSnapshot) -> ComponentResult:
    resp = snapshot.responsiveness
    if resp.no_response_after_5_days:
        return _component(
            "responsiveness", WEIGHT_RESPONSIVENESS, VerificationStatus.VERIFIED_FALSE, 0, True, True
        )
    if not resp.observed or resp.response_time_minutes is None:
        return _component(
            "responsiveness", WEIGHT_RESPONSIVENESS, VerificationStatus.UNKNOWN, 0, True, False
        )
    minutes = resp.response_time_minutes
    for max_minutes, points, status in _RESPONSIVENESS_BANDS:
        if minutes <= max_minutes:
            return _component("responsiveness", WEIGHT_RESPONSIVENESS, status, points, True, True)
    return _component(
        "responsiveness", WEIGHT_RESPONSIVENESS, VerificationStatus.PARTIAL, 2, True, True
    )


def _seo_basics_status(website: ComponentResult, seo_leaves: list[ComponentResult]) -> VerificationStatus:
    if website.status == VerificationStatus.VERIFIED_FALSE:
        return VerificationStatus.VERIFIED_FALSE
    if website.status == VerificationStatus.UNKNOWN:
        return VerificationStatus.UNKNOWN
    statuses = {leaf.status for leaf in seo_leaves}
    if statuses == {VerificationStatus.VERIFIED_TRUE}:
        return VerificationStatus.VERIFIED_TRUE
    if statuses == {VerificationStatus.VERIFIED_FALSE}:
        return VerificationStatus.VERIFIED_FALSE
    if any(leaf.observed for leaf in seo_leaves):
        return VerificationStatus.PARTIAL
    return VerificationStatus.UNKNOWN


def _build_gap(code: GapCode, component: ComponentResult, snapshot: ScoringSnapshot, field_name: str) -> GapResult:
    label, mechanism_key, next_check = _GAP_META[code]
    severity = (
        GapSeverity.HIGH
        if component.criterion_weight >= 20
        else GapSeverity.MEDIUM
        if component.criterion_weight >= 10
        else GapSeverity.LOW
    )
    return GapResult(
        code=code,
        label=label,
        criterion_weight=component.criterion_weight,
        severity=severity,
        evidence_ids=snapshot.evidence_ids_by_field.get(field_name, []),
        observed_fact=f"{component.name} verified as {component.status.value}",
        mechanism_text_key=mechanism_key,
        recommended_next_check=next_check,
    )


def compute_growth_score(
    snapshot: ScoringSnapshot,
    *,
    min_coverage: float = PUBLICATION_MIN_COVERAGE_DEFAULT,
) -> ScoreResult:
    website = _score_owned_website(snapshot)
    seo_title = _score_seo_leaf("seo_title", WEIGHT_SEO_TITLE, website, snapshot.seo_title_status)
    seo_meta = _score_seo_leaf(
        "seo_meta_description", WEIGHT_SEO_META_DESCRIPTION, website, snapshot.seo_meta_description_status
    )
    seo_copy = _score_seo_leaf(
        "seo_product_copy", WEIGHT_SEO_PRODUCT_COPY, website, snapshot.seo_product_copy_status
    )
    seo_structured = _score_seo_leaf(
        "seo_structured_data", WEIGHT_SEO_STRUCTURED_DATA, website, snapshot.seo_structured_data_status
    )
    email = _score_email_capture(snapshot)
    gbp = _score_gbp(snapshot)
    responsiveness = _score_responsiveness(snapshot)

    components = [website, seo_title, seo_meta, seo_copy, seo_structured, email, gbp, responsiveness]

    applicable_weight = sum(c.criterion_weight for c in components if c.applicable)
    observed_weight = sum(c.criterion_weight for c in components if c.observed)
    raw_points = sum(c.points_earned for c in components if c.observed)

    growth_score = round(100 * raw_points / observed_weight) if observed_weight > 0 else None
    evidence_coverage = (observed_weight / applicable_weight) if applicable_weight > 0 else 0.0

    gaps: list[GapResult] = []
    if website.status == VerificationStatus.VERIFIED_FALSE:
        gaps.append(_build_gap(GapCode.NO_OWNED_WEBSITE, website, snapshot, "owned_website"))
    elif website.status == VerificationStatus.VERIFIED_TRUE:
        # Only surface child SEO gaps once the site itself is confirmed to exist;
        # NO_OWNED_WEBSITE already explains SEO unavailability otherwise.
        for code, component, field_name in (
            (GapCode.SEO_TITLE_GAP, seo_title, "seo_title"),
            (GapCode.SEO_META_DESCRIPTION_GAP, seo_meta, "seo_meta_description"),
            (GapCode.SEO_PRODUCT_COPY_GAP, seo_copy, "seo_product_copy"),
            (GapCode.SEO_PRODUCT_STRUCTURED_DATA_GAP, seo_structured, "seo_structured_data"),
        ):
            if component.status == VerificationStatus.VERIFIED_FALSE:
                gaps.append(_build_gap(code, component, snapshot, field_name))

    if email.status == VerificationStatus.VERIFIED_FALSE:
        gaps.append(_build_gap(GapCode.NO_EMAIL_CAPTURE, email, snapshot, "email_capture"))

    if gbp.applicable and gbp.observed and gbp.status == VerificationStatus.VERIFIED_FALSE:
        gaps.append(_build_gap(GapCode.GBP_MISSING_WHEN_RELEVANT, gbp, snapshot, "gbp_presence"))

    if responsiveness.observed and responsiveness.status in (
        VerificationStatus.PARTIAL,
        VerificationStatus.VERIFIED_FALSE,
    ):
        gaps.append(_build_gap(GapCode.SLOW_RESPONSE_OBSERVED, responsiveness, snapshot, "responsiveness"))

    def _dependency_rank(gap: GapResult) -> int:
        if gap.code == GapCode.NO_OWNED_WEBSITE:
            return 0
        if gap.code.value.startswith("SEO_"):
            return 1
        return 2

    def _freshness_key(gap: GapResult) -> float:
        field_name = {
            GapCode.NO_OWNED_WEBSITE: "owned_website",
            GapCode.SEO_TITLE_GAP: "seo_title",
            GapCode.SEO_META_DESCRIPTION_GAP: "seo_meta_description",
            GapCode.SEO_PRODUCT_COPY_GAP: "seo_product_copy",
            GapCode.SEO_PRODUCT_STRUCTURED_DATA_GAP: "seo_structured_data",
            GapCode.NO_EMAIL_CAPTURE: "email_capture",
            GapCode.GBP_MISSING_WHEN_RELEVANT: "gbp_presence",
            GapCode.SLOW_RESPONSE_OBSERVED: "responsiveness",
        }[gap.code]
        observed_at = snapshot.observed_at_by_field.get(field_name)
        # More recent evidence sorts first among ties (negative timestamp ascending).
        return -observed_at.timestamp() if observed_at else 0.0

    gaps.sort(key=lambda g: (-g.criterion_weight, _dependency_rank(g), _freshness_key(g)))
    top_gaps = gaps[:4]

    blocker_codes: list[PublicationBlockerCode] = []
    if website.status not in (VerificationStatus.VERIFIED_TRUE, VerificationStatus.VERIFIED_FALSE):
        blocker_codes.append(PublicationBlockerCode.OWNED_WEBSITE_UNKNOWN)
    if evidence_coverage < min_coverage:
        blocker_codes.append(PublicationBlockerCode.COVERAGE_BELOW_THRESHOLD)
    if any(not gap.evidence_ids for gap in top_gaps):
        blocker_codes.append(PublicationBlockerCode.GAP_MISSING_EVIDENCE)

    publication_eligible = len(blocker_codes) == 0

    return ScoreResult(
        growth_score=growth_score,
        score_version=SCORE_VERSION,
        components=components,
        applicable_weight=applicable_weight,
        observed_weight=observed_weight,
        evidence_coverage=round(evidence_coverage, 4),
        top_gaps=top_gaps,
        publication_eligible=publication_eligible,
        blocker_codes=blocker_codes,
        seo_basics_status=_seo_basics_status(website, [seo_title, seo_meta, seo_copy, seo_structured]),
        responsiveness_status=responsiveness.status if responsiveness.observed else VerificationStatus.UNKNOWN,
    )
