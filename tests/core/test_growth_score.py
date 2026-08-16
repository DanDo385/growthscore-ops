from datetime import UTC, datetime

from growthscore_ops.domain.enums import GapCode, PublicationBlockerCode, VerificationStatus
from growthscore_ops.domain.schemas import ResponsivenessInput, ScoringSnapshot
from growthscore_ops.scoring.growth_score import compute_growth_score

V = VerificationStatus
NOW = datetime(2026, 8, 16, tzinfo=UTC)


def _evidence_ids(field: str, eid: str = "ev-1") -> dict:
    return {field: [eid]}


def full_pass_snapshot() -> ScoringSnapshot:
    return ScoringSnapshot(
        owned_website_status=V.VERIFIED_TRUE,
        seo_title_status=V.VERIFIED_TRUE,
        seo_meta_description_status=V.VERIFIED_TRUE,
        seo_product_copy_status=V.VERIFIED_TRUE,
        seo_structured_data_status=V.VERIFIED_TRUE,
        email_capture_status=V.VERIFIED_TRUE,
        gbp_relevant_status=V.VERIFIED_TRUE,
        gbp_status=V.VERIFIED_TRUE,
        responsiveness=ResponsivenessInput(observed=True, response_time_minutes=30),
        evidence_ids_by_field={
            "owned_website": ["ev-website"],
            "seo_title": ["ev-title"],
            "seo_meta_description": ["ev-meta"],
            "seo_product_copy": ["ev-copy"],
            "seo_structured_data": ["ev-structured"],
            "email_capture": ["ev-email"],
            "gbp_presence": ["ev-gbp"],
            "responsiveness": ["ev-resp"],
        },
        observed_at_by_field={},
    )


def test_full_pass_scores_100_with_full_coverage():
    result = compute_growth_score(full_pass_snapshot())
    assert result.growth_score == 100
    assert result.applicable_weight == 100
    assert result.observed_weight == 100
    assert result.evidence_coverage == 1.0
    assert result.publication_eligible is True
    assert result.blocker_codes == []
    assert result.top_gaps == []


def test_verified_false_website_scores_zero_and_no_child_seo_gaps():
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.VERIFIED_FALSE
    result = compute_growth_score(snapshot)

    website = next(c for c in result.components if c.name == "owned_website")
    assert website.points_earned == 0
    assert website.observed is True  # a definite false is still "observed"

    seo_components = [c for c in result.components if c.name.startswith("seo_")]
    assert all(c.points_earned == 0 and c.observed for c in seo_components)

    # No owned website => don't pad the report with 4 redundant SEO gaps.
    gap_codes = {g.code for g in result.top_gaps}
    assert GapCode.NO_OWNED_WEBSITE in gap_codes
    assert not gap_codes & {
        GapCode.SEO_TITLE_GAP,
        GapCode.SEO_META_DESCRIPTION_GAP,
        GapCode.SEO_PRODUCT_COPY_GAP,
        GapCode.SEO_PRODUCT_STRUCTURED_DATA_GAP,
    }


def test_unknown_website_blocks_publication_and_excludes_from_observed():
    """Regression: an unknown (not verified_false) website must never be
    treated as a confirmed absence, and must block publication outright."""
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.UNKNOWN
    result = compute_growth_score(snapshot)

    website = next(c for c in result.components if c.name == "owned_website")
    assert website.status == V.UNKNOWN
    assert website.observed is False
    assert website.applicable is True  # still counted in applicable_weight

    assert result.publication_eligible is False
    assert PublicationBlockerCode.OWNED_WEBSITE_UNKNOWN in result.blocker_codes
    # An unverified website must not fabricate a NO_OWNED_WEBSITE gap.
    assert not any(g.code == GapCode.NO_OWNED_WEBSITE for g in result.top_gaps)


def test_stale_website_also_blocks_publication():
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.STALE
    result = compute_growth_score(snapshot)
    assert result.publication_eligible is False
    assert PublicationBlockerCode.OWNED_WEBSITE_UNKNOWN in result.blocker_codes


def test_unknown_seo_criterion_excluded_from_observed_not_scored_as_failure():
    snapshot = full_pass_snapshot()
    snapshot.seo_title_status = V.UNKNOWN
    result = compute_growth_score(snapshot)

    seo_title = next(c for c in result.components if c.name == "seo_title")
    assert seo_title.observed is False
    assert seo_title.points_earned == 0
    # Unknown criteria do not become gaps.
    assert not any(g.code == GapCode.SEO_TITLE_GAP for g in result.top_gaps)


def test_failed_evidence_lookup_cannot_become_a_verified_gap():
    """A failed/absent lookup (unknown) must never surface as a gap; only a
    positively verified_false criterion can."""
    snapshot = full_pass_snapshot()
    snapshot.email_capture_status = V.UNKNOWN
    snapshot.gbp_status = V.UNKNOWN
    result = compute_growth_score(snapshot)

    gap_codes = {g.code for g in result.top_gaps}
    assert GapCode.NO_EMAIL_CAPTURE not in gap_codes
    assert GapCode.GBP_MISSING_WHEN_RELEVANT not in gap_codes


def test_gbp_not_applicable_when_not_relevant():
    snapshot = full_pass_snapshot()
    snapshot.gbp_relevant_status = V.VERIFIED_FALSE
    snapshot.gbp_status = V.UNKNOWN
    result = compute_growth_score(snapshot)

    gbp = next(c for c in result.components if c.name == "gbp")
    assert gbp.status == V.NOT_APPLICABLE
    assert gbp.applicable is False
    assert gbp.observed is False
    assert result.applicable_weight == 85  # 100 - 15
    assert result.observed_weight == 85
    assert result.growth_score == 100  # nothing lost: gbp fully excluded
    assert not any(g.code == GapCode.GBP_MISSING_WHEN_RELEVANT for g in result.top_gaps)


def test_gbp_relevance_unknown_never_described_as_missing():
    snapshot = full_pass_snapshot()
    snapshot.gbp_relevant_status = V.UNKNOWN
    result = compute_growth_score(snapshot)

    gbp = next(c for c in result.components if c.name == "gbp")
    assert gbp.status == V.UNKNOWN
    assert gbp.applicable is True
    assert gbp.observed is False
    assert not any(g.code == GapCode.GBP_MISSING_WHEN_RELEVANT for g in result.top_gaps)


def test_email_capture_partial_earns_half_credit():
    snapshot = full_pass_snapshot()
    snapshot.email_capture_status = V.PARTIAL
    result = compute_growth_score(snapshot)
    email = next(c for c in result.components if c.name == "email_capture")
    assert email.points_earned == 10
    assert email.observed is True


def test_responsiveness_bands():
    cases = [(30, 10), (120, 8), (1440 + 30, 5), (60 * 49, 2)]
    for minutes, expected_points in cases:
        snapshot = full_pass_snapshot()
        snapshot.responsiveness = ResponsivenessInput(observed=True, response_time_minutes=minutes)
        result = compute_growth_score(snapshot)
        responsiveness = next(c for c in result.components if c.name == "responsiveness")
        assert responsiveness.points_earned == expected_points, minutes


def test_responsiveness_no_response_after_5_days_scores_zero_and_gaps():
    snapshot = full_pass_snapshot()
    snapshot.responsiveness = ResponsivenessInput(observed=True, no_response_after_5_days=True)
    result = compute_growth_score(snapshot)
    responsiveness = next(c for c in result.components if c.name == "responsiveness")
    assert responsiveness.points_earned == 0
    assert responsiveness.observed is True
    assert any(g.code == GapCode.SLOW_RESPONSE_OBSERVED for g in result.top_gaps)


def test_responsiveness_not_observed_is_unknown_and_excluded():
    snapshot = full_pass_snapshot()
    snapshot.responsiveness = ResponsivenessInput()
    result = compute_growth_score(snapshot)
    responsiveness = next(c for c in result.components if c.name == "responsiveness")
    assert responsiveness.status == V.UNKNOWN
    assert responsiveness.observed is False
    assert result.observed_weight == 90


def test_publication_coverage_gate_blocks_below_threshold():
    snapshot = full_pass_snapshot()
    # Push several criteria to unknown so observed_weight/applicable_weight < 0.70
    snapshot.seo_title_status = V.UNKNOWN
    snapshot.seo_meta_description_status = V.UNKNOWN
    snapshot.seo_product_copy_status = V.UNKNOWN
    snapshot.seo_structured_data_status = V.UNKNOWN
    snapshot.gbp_status = V.UNKNOWN
    result = compute_growth_score(snapshot)
    assert result.evidence_coverage < 0.70
    assert PublicationBlockerCode.COVERAGE_BELOW_THRESHOLD in result.blocker_codes
    assert result.publication_eligible is False


def test_no_padded_gaps_returns_fewer_than_four_when_unsupported():
    snapshot = full_pass_snapshot()
    snapshot.email_capture_status = V.VERIFIED_FALSE  # exactly one verified failure
    result = compute_growth_score(snapshot)
    assert len(result.top_gaps) == 1
    assert result.top_gaps[0].code == GapCode.NO_EMAIL_CAPTURE


def test_top_gaps_capped_at_four_and_ranked_by_weight():
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.VERIFIED_FALSE  # weight 30
    snapshot.email_capture_status = V.VERIFIED_FALSE  # weight 20
    snapshot.gbp_status = V.VERIFIED_FALSE  # weight 15
    snapshot.responsiveness = ResponsivenessInput(observed=True, no_response_after_5_days=True)  # weight 10
    result = compute_growth_score(snapshot)
    assert len(result.top_gaps) == 4
    weights = [g.criterion_weight for g in result.top_gaps]
    assert weights == sorted(weights, reverse=True)
    assert result.top_gaps[0].code == GapCode.NO_OWNED_WEBSITE


def test_every_gap_carries_evidence_ids():
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.VERIFIED_FALSE
    result = compute_growth_score(snapshot)
    assert result.top_gaps
    assert all(gap.evidence_ids for gap in result.top_gaps)


def test_gap_missing_evidence_blocks_publication():
    snapshot = full_pass_snapshot()
    snapshot.owned_website_status = V.VERIFIED_FALSE
    snapshot.evidence_ids_by_field = {}  # simulate a gap with no linked evidence
    result = compute_growth_score(snapshot)
    assert PublicationBlockerCode.GAP_MISSING_EVIDENCE in result.blocker_codes
    assert result.publication_eligible is False


def test_momentum_has_no_input_surface_on_the_scoring_snapshot():
    """Regression: ScoringSnapshot must have no momentum-shaped field, so a
    momentum-heavy prospect and a momentum-free prospect with identical
    diagnostic evidence always produce the identical Growth Score."""
    assert not any("momentum" in field for field in ScoringSnapshot.model_fields)

    snapshot_a = full_pass_snapshot()
    snapshot_b = full_pass_snapshot()
    # snapshot_b represents a prospect with huge momentum, but momentum has no
    # field to attach to on ScoringSnapshot at all -- scores must still match.
    assert compute_growth_score(snapshot_a).growth_score == compute_growth_score(snapshot_b).growth_score
