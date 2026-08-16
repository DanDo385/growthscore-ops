"""Candidate owned-domain discovery from explicit links in supplied evidence.

Per SYSTEM_SPEC.md section 8 and the lane B brief: this does not build a
general search-engine scraper. Candidate domains come only from explicit
links present in evidence an adapter or manual import already supplied, or
from an explicit ``candidate_website_urls`` list the caller supplied. A
marketplace storefront, link-in-bio aggregator, or social profile is never
treated as an owned website (SYSTEM_SPEC.md section 4).
"""

from __future__ import annotations

from urllib.parse import urlsplit

from ..contracts import Evidence
from .models import CandidateDomain

# Marketplace, social, and link-aggregator domains are never an owned
# website, regardless of how they were discovered. This list is deliberately
# narrow and explicit rather than a heuristic, per the "no search-engine
# scraper" and "no invented endpoint/behavior" constraints.
NON_OWNED_DOMAINS = frozenset(
    {
        "etsy.com",
        "whatnot.com",
        "ebay.com",
        "instagram.com",
        "tiktok.com",
        "facebook.com",
        "fb.com",
        "twitter.com",
        "x.com",
        "youtube.com",
        "pinterest.com",
        "snapchat.com",
        "discord.gg",
        "amazon.com",
        "linktr.ee",
        "beacons.ai",
        "linkin.bio",
        "msha.ke",
        "bio.link",
        "campsite.bio",
        "carrd.co",
        "solo.to",
    }
)


def _root_domain(host: str) -> str:
    host = host.lower()
    if host.startswith("www."):
        host = host[len("www."):]
    return host


def _is_non_owned(domain: str) -> bool:
    domain = domain.lower()
    return any(domain == d or domain.endswith("." + d) for d in NON_OWNED_DOMAINS)


def _domain_of(url: str) -> str | None:
    host = urlsplit(url).hostname
    if not host:
        return None
    return _root_domain(host)


def discover_candidate_domains(
    source_evidence: list[Evidence],
    candidate_website_urls: list[str] | None = None,
) -> list[CandidateDomain]:
    """Return deduplicated candidate owned domains, highest confidence first.

    Marketplace/social/link-aggregator domains are excluded entirely, never
    merely down-ranked, so they cannot become the selected owned website.
    """

    found: dict[str, CandidateDomain] = {}

    for item in source_evidence:
        if item.field_name != "profile_links":
            continue
        links = item.observed_value or []
        for url in links:
            domain = _domain_of(url)
            if not domain or _is_non_owned(domain):
                continue
            candidate = CandidateDomain(
                domain=domain,
                url=url,
                confidence=0.6,
                reason="explicit link in source profile evidence",
                evidence_id=item.id,
            )
            existing = found.get(domain)
            if existing is None or candidate.confidence > existing.confidence:
                found[domain] = candidate

    for url in candidate_website_urls or []:
        domain = _domain_of(url)
        if not domain or _is_non_owned(domain):
            continue
        candidate = CandidateDomain(
            domain=domain,
            url=url,
            confidence=0.8,
            reason="explicitly supplied candidate website URL",
        )
        existing = found.get(domain)
        if existing is None or candidate.confidence > existing.confidence:
            found[domain] = candidate

    return sorted(found.values(), key=lambda c: c.confidence, reverse=True)
