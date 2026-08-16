"""Orchestrates reverse-footprint analysis end to end (SYSTEM_SPEC.md section 8).

This is the only module in the footprint package that composes the others.
It performs no network I/O itself; all fetching goes through the
caller-supplied ``BoundedFetcher`` (which enforces the SSRF guard, robots
policy, timeouts, size limits, and content-type allowlist) so this function
is exercised in tests with a ``StaticTransport`` and no real network calls.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from ..contracts import Blocker, CollectionMethod, Evidence, VerificationStatus
from .domain_discovery import discover_candidate_domains
from .email_capture import detect_email_capture
from .fetcher import BoundedFetcher
from .gbp import build_gbp_observation
from .html_parser import parse_html, product_copy_heuristic, validate_product_json_ld
from .local_relevance import assess_local_relevance
from .models import (
    FetchOutcome,
    PageObservation,
    ReverseFootprintInput,
    ReverseFootprintOutput,
    SelectedOwnedWebsite,
)

DEFAULT_MAX_PAGES = 5


def _same_domain(url: str, domain: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[len("www."):]
    return host == domain


def _outcome_to_blocker(outcome: FetchOutcome) -> Blocker:
    return Blocker(
        code=outcome.error_code or outcome.outcome.upper(),
        message=f"page sample for {outcome.url} resulted in {outcome.outcome}",
        recommended_alternative=(
            "retry with an authorized fetch policy or supply a manual observation"
        ),
    )


def analyze_reverse_footprint(
    footprint_input: ReverseFootprintInput,
    *,
    fetcher: BoundedFetcher,
    now: str,
    max_pages: int = DEFAULT_MAX_PAGES,
    footer_sampled: bool = False,
) -> ReverseFootprintOutput:
    platform = footprint_input.prospect_identity.source_platform

    candidates = discover_candidate_domains(
        footprint_input.source_evidence, footprint_input.candidate_website_urls
    )

    output = ReverseFootprintOutput(candidate_domains=candidates, freshness=now)

    for candidate in candidates:
        output.evidence.append(
            Evidence(
                field_name="candidate_owned_domain",
                observed_value={"domain": candidate.domain, "url": candidate.url, "reason": candidate.reason},
                verification_status=VerificationStatus.PARTIAL,
                source_url=candidate.url,
                source_platform=platform,
                collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
                observed_at=now,
            )
        )

    if not candidates:
        output.selected_owned_website = SelectedOwnedWebsite(
            status=VerificationStatus.UNKNOWN,
            url=None,
            candidate=None,
            reasons=("no candidate owned domain found in supplied source evidence; absence is not verified",),
        )
        output.email_capture = detect_email_capture([], sampled_footer=footer_sampled)
        local_texts = _local_relevance_texts(footprint_input, [])
        output.local_relevance = assess_local_relevance(local_texts)
        output.gbp = build_gbp_observation(
            local_relevance_status=output.local_relevance.status,
            observation=footprint_input.gbp_observation,
        )
        return output

    primary = candidates[0]
    sample_urls = [primary.url]
    for link in footprint_input.candidate_website_urls or []:
        if len(sample_urls) >= max_pages:
            break
        if link not in sample_urls and _same_domain(link, primary.domain):
            sample_urls.append(link)
    sample_urls = sample_urls[:max_pages]

    fetched_pages: list[tuple[str, object]] = []
    any_verified_fetch = False

    for url in sample_urls:
        outcome, body = fetcher.fetch(url, fetched_at=now)
        output.fetch_outcomes.append(outcome)

        if outcome.outcome != "fetched" or body is None:
            output.blockers.append(_outcome_to_blocker(outcome))
            output.page_observations.append(PageObservation(url=url, fetch_outcome=outcome))
            continue

        parsed = parse_html(body)
        fetched_pages.append((url, parsed))

        output.page_observations.append(
            PageObservation(
                url=url,
                fetch_outcome=outcome,
                title=parsed.title,
                meta_description=parsed.meta_description,
                canonical_url=parsed.canonical_url,
            )
        )
        output.evidence.append(
            Evidence(
                field_name="page_title_meta_canonical",
                observed_value={
                    "title": parsed.title,
                    "meta_description": parsed.meta_description,
                    "canonical_url": parsed.canonical_url,
                },
                verification_status=VerificationStatus.VERIFIED_TRUE,
                source_url=url,
                source_platform=platform,
                collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
                observed_at=now,
            )
        )

        copy_result = product_copy_heuristic(url, parsed)
        output.product_copy_results.append(copy_result)
        output.evidence.append(
            Evidence(
                field_name="product_copy_heuristic",
                observed_value={"has_descriptive_copy": copy_result.has_descriptive_copy, "reasons": list(copy_result.reasons)},
                verification_status=copy_result.status,
                source_url=url,
                source_platform=platform,
                collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
                observed_at=now,
            )
        )

        for ld_result in validate_product_json_ld(url, parsed):
            output.json_ld_results.append(ld_result)
            output.evidence.append(
                Evidence(
                    field_name="product_json_ld",
                    observed_value={"found": ld_result.found, "valid": ld_result.valid, "key_fields": ld_result.key_fields},
                    verification_status=(
                        VerificationStatus.VERIFIED_TRUE
                        if ld_result.valid
                        else VerificationStatus.VERIFIED_FALSE
                        if ld_result.found
                        else VerificationStatus.UNKNOWN
                    ),
                    source_url=url,
                    source_platform=platform,
                    collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
                    observed_at=now,
                )
            )

        if outcome.http_status is not None and 200 <= outcome.http_status < 300:
            any_verified_fetch = True

    if any_verified_fetch:
        output.selected_owned_website = SelectedOwnedWebsite(
            status=VerificationStatus.VERIFIED_TRUE,
            url=primary.url,
            candidate=primary,
            reasons=(f"successfully fetched {primary.url} with a 2xx response",),
        )
    else:
        output.selected_owned_website = SelectedOwnedWebsite(
            status=VerificationStatus.UNKNOWN,
            url=primary.url,
            candidate=primary,
            reasons=("candidate domain found but no sampled page could be fetched and verified; a failed/blocked fetch is unknown, not absent",),
        )

    output.email_capture = detect_email_capture(fetched_pages, sampled_footer=footer_sampled)
    output.evidence.append(
        Evidence(
            field_name="email_capture",
            observed_value={
                "has_form": output.email_capture.has_form,
                "has_marketing_disclosure": output.email_capture.has_marketing_disclosure,
                "reasons": list(output.email_capture.reasons),
            },
            verification_status=output.email_capture.status,
            source_url=output.email_capture.sample_url,
            source_platform=platform,
            collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
            observed_at=now,
        )
    )

    local_texts = _local_relevance_texts(footprint_input, fetched_pages)
    output.local_relevance = assess_local_relevance(local_texts)
    output.evidence.append(
        Evidence(
            field_name="local_physical_relevance",
            observed_value={"matched_signals": list(output.local_relevance.matched_signals), "reasons": list(output.local_relevance.reasons)},
            verification_status=output.local_relevance.status,
            source_url=footprint_input.source_profile_url,
            source_platform=platform,
            collection_method=CollectionMethod.AUTHORIZED_PUBLIC_FETCH,
            observed_at=now,
        )
    )

    output.gbp = build_gbp_observation(
        local_relevance_status=output.local_relevance.status,
        observation=footprint_input.gbp_observation,
    )
    if footprint_input.gbp_observation is not None:
        output.evidence.append(
            Evidence(
                field_name="gbp_status",
                observed_value={"status": output.gbp.status.value, "note": output.gbp.note},
                verification_status=output.gbp.status,
                source_url=None,
                source_platform=platform,
                collection_method=CollectionMethod.MANUAL_OBSERVATION,
                observed_at=now,
            )
        )

    return output


def _local_relevance_texts(
    footprint_input: ReverseFootprintInput, fetched_pages: list[tuple[str, object]]
) -> list[tuple[str, str]]:
    texts: list[tuple[str, str]] = []
    for item in footprint_input.source_evidence:
        if item.field_name == "profile_bio_text" and isinstance(item.observed_value, str):
            texts.append((item.source_url or "source_profile", item.observed_value))
    for url, parsed in fetched_pages:
        texts.append((url, parsed.text_content))
    return texts
