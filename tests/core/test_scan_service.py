from datetime import timedelta

from growthscore_ops.domain.enums import (
    CollectionMethod,
    ProspectStatus,
    PublicationBlockerCode,
    VerificationStatus,
)
from growthscore_ops.domain.schemas import EvidenceCreate
from growthscore_ops.services.prospects import add_evidence
from growthscore_ops.services.scan_service import run_scan

from .conftest import make_prospect


def _add(session, prospect_id, field_name, status, observed_at, value=None, expires_at=None):
    return add_evidence(
        session,
        EvidenceCreate(
            prospect_id=prospect_id,
            field_name=field_name,
            observed_value=value,
            verification_status=status,
            collection_method=CollectionMethod.FIXTURE.value,
            observed_at=observed_at,
            expires_at=expires_at,
        ),
    )


def _seed_full_pass(session, prospect, now):
    _add(session, prospect.id, "owned_website", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "seo_title", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "seo_meta_description", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "seo_product_copy", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "seo_structured_data", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "email_capture", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "gbp_relevant", VerificationStatus.VERIFIED_TRUE, now)
    _add(session, prospect.id, "gbp_presence", VerificationStatus.VERIFIED_TRUE, now)
    _add(
        session,
        prospect.id,
        "responsiveness",
        VerificationStatus.VERIFIED_TRUE,
        now,
        value={"response_time_minutes": 20},
    )


def test_run_scan_persists_score_and_updates_prospect(session, now):
    prospect = make_prospect(session)
    _seed_full_pass(session, prospect, now)

    scan, result = run_scan(session, prospect, now=now)

    assert scan.growth_score == 100
    assert prospect.growth_score == 100
    assert prospect.evidence_coverage == 1.0
    assert prospect.status == ProspectStatus.ELIGIBLE
    assert prospect.last_scanned_at == now
    assert prospect.top_gaps == []


def test_run_scan_uses_latest_evidence_per_field(session, now):
    prospect = make_prospect(session)
    _seed_full_pass(session, prospect, now - timedelta(days=5))
    # A newer contradicting observation should win.
    _add(session, prospect.id, "owned_website", VerificationStatus.VERIFIED_FALSE, now)

    scan, result = run_scan(session, prospect, now=now)
    assert scan.growth_score < 100
    assert prospect.owned_website_status == VerificationStatus.VERIFIED_FALSE


def test_run_scan_treats_old_evidence_as_stale_and_excludes_it(session, now):
    from growthscore_ops.config import Settings

    prospect = make_prospect(session)
    _seed_full_pass(session, prospect, now - timedelta(days=90))

    settings = Settings(evidence_freshness_days=30)
    scan, result = run_scan(session, prospect, now=now, settings=settings)

    assert PublicationBlockerCode.OWNED_WEBSITE_UNKNOWN in result.blocker_codes
    assert result.growth_score is None
    assert prospect.status == ProspectStatus.NEEDS_EVIDENCE


def test_run_scan_needs_evidence_status_when_gate_fails(session, now):
    prospect = make_prospect(session)
    _add(session, prospect.id, "owned_website", VerificationStatus.UNKNOWN, now)

    scan, result = run_scan(session, prospect, now=now)
    assert result.publication_eligible is False
    assert prospect.status == ProspectStatus.NEEDS_EVIDENCE
    assert prospect.growth_score is None


def test_run_scan_does_not_regress_a_contacted_prospect_status(session, now):
    prospect = make_prospect(session)
    _seed_full_pass(session, prospect, now)
    prospect.status = ProspectStatus.CONTACTED
    session.flush()

    run_scan(session, prospect, now=now)
    assert prospect.status == ProspectStatus.CONTACTED
