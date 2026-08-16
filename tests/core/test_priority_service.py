
from growthscore_ops.config import Settings
from growthscore_ops.domain.enums import (
    CollectionMethod,
    Lane,
    MomentumSignalType,
    ProspectStatus,
    SourcePlatform,
    VerificationStatus,
)
from growthscore_ops.domain.schemas import EvidenceCreate, MomentumObservationCreate
from growthscore_ops.services.priority_service import assign_lanes_and_persist
from growthscore_ops.services.prospects import add_evidence, add_momentum_observation
from growthscore_ops.services.scan_service import run_scan

from .conftest import make_prospect


def _seed_scored_prospect(session, now, *, handle, momentum_value, gap: bool):
    prospect = make_prospect(session, handle=handle)
    website_status = VerificationStatus.VERIFIED_FALSE if gap else VerificationStatus.VERIFIED_TRUE
    add_evidence(
        session,
        EvidenceCreate(
            prospect_id=prospect.id,
            field_name="owned_website",
            verification_status=website_status,
            collection_method=CollectionMethod.FIXTURE.value,
            observed_at=now,
        ),
    )
    # Evidence every other criterion regardless of `gap` so coverage reflects a
    # normally-scanned prospect whose only failure (if any) is the website.
    for field in (
        "seo_title",
        "seo_meta_description",
        "seo_product_copy",
        "seo_structured_data",
        "email_capture",
    ):
        add_evidence(
            session,
            EvidenceCreate(
                prospect_id=prospect.id,
                field_name=field,
                verification_status=VerificationStatus.VERIFIED_TRUE,
                collection_method=CollectionMethod.FIXTURE.value,
                observed_at=now,
            ),
        )
    add_evidence(
        session,
        EvidenceCreate(
            prospect_id=prospect.id,
            field_name="gbp_relevant",
            verification_status=VerificationStatus.VERIFIED_FALSE,
            collection_method=CollectionMethod.FIXTURE.value,
            observed_at=now,
        ),
    )
    add_momentum_observation(
        session,
        MomentumObservationCreate(
            prospect_id=prospect.id,
            platform=SourcePlatform.ETSY,
            signal_type=MomentumSignalType.SALES_VELOCITY,
            value=momentum_value,
            unit="sales_per_week",
            is_velocity=True,
            verification_status=VerificationStatus.VERIFIED_TRUE,
            observed_at=now,
        ),
    )
    run_scan(session, prospect, now=now)
    return prospect


def test_lone_prospect_has_no_comparable_momentum_cohort(session, now):
    prospect = _seed_scored_prospect(
        session, now, handle="https://etsy.com/shop/solo", momentum_value=10.0, gap=True
    )
    results = assign_lanes_and_persist(session, [prospect], now=now)
    assert results[prospect.id].outreach_priority is None
    assert prospect.lane == Lane.UNASSIGNED


def test_high_momentum_high_gap_prospect_ranks_above_low_momentum_prospect(session, now):
    low = _seed_scored_prospect(
        session, now, handle="https://etsy.com/shop/low", momentum_value=1.0, gap=False
    )
    high = _seed_scored_prospect(
        session, now, handle="https://etsy.com/shop/high", momentum_value=100.0, gap=True
    )
    results = assign_lanes_and_persist(session, [low, high], now=now)
    assert results[high.id].outreach_priority > results[low.id].outreach_priority


def test_high_intent_requires_top_fraction_and_momentum_and_coverage(session, now):
    prospects = []
    for i in range(10):
        prospects.append(
            _seed_scored_prospect(
                session,
                now,
                handle=f"https://etsy.com/shop/p{i}",
                momentum_value=float(i),
                gap=(i >= 8),  # only the top-momentum prospects have a verified fixable gap
            )
        )
    settings = Settings(
        high_intent_top_priority_fraction=0.10,
        high_intent_momentum_percentile=0.80,
        high_intent_min_coverage=0.80,
        publication_min_coverage=0.70,
    )
    assign_lanes_and_persist(session, prospects, now=now, settings=settings)
    lanes = {p.handle_or_shop_url: p.lane for p in prospects}
    # Only the single highest-momentum, highest-priority, gap-carrying prospect
    # should qualify for the top 10% high-intent lane.
    assert lanes["https://etsy.com/shop/p9"] == Lane.HIGH_INTENT
    assert all(
        lanes[f"https://etsy.com/shop/p{i}"] != Lane.HIGH_INTENT for i in range(9)
    )


def test_suppressed_prospect_never_gets_a_lane(session, now):
    prospect = _seed_scored_prospect(
        session, now, handle="https://etsy.com/shop/suppressed", momentum_value=50.0, gap=True
    )
    other = _seed_scored_prospect(
        session, now, handle="https://etsy.com/shop/other", momentum_value=10.0, gap=True
    )
    prospect.status = ProspectStatus.SUPPRESSED
    session.flush()

    assign_lanes_and_persist(session, [prospect, other], now=now)
    assert prospect.lane == Lane.UNASSIGNED
