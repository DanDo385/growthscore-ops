"""Local/physical relevance signal extraction from verified evidence text.

Per SYSTEM_SPEC.md section 4: relevance must come from verified local or
physical signals such as local pickup, a studio/store address, public fairs
or markets, service area, or in-person appointments. Absence of a positive
signal is never treated as a verified negative; only an explicit statement
of online-only/no-physical-presence counts as verified_false.
"""

from __future__ import annotations

import re

from ..contracts import VerificationStatus
from .models import LocalRelevanceObservation

_POSITIVE_KEYWORDS = (
    "local pickup",
    "in-store pickup",
    "curbside pickup",
    "studio",
    "storefront",
    "store address",
    "visit us at",
    "farmers market",
    "craft fair",
    "pop-up shop",
    "pop up shop",
    "service area",
    "by appointment",
    "in-person",
    "in person",
)

_NEGATIVE_PHRASES = (
    "online only",
    "online-only",
    "no physical location",
    "no local pickup",
    "we do not offer local pickup",
    "ships worldwide only",
    "digital download only",
)

# A conservative US-style street-address pattern: a leading number followed
# by one or more words and a common street-type abbreviation.
_ADDRESS_RE = re.compile(
    r"\b\d{1,6}\s+[A-Za-z0-9.'\s]{1,40}\b"
    r"(street|st\.?|avenue|ave\.?|road|rd\.?|boulevard|blvd\.?|drive|dr\.?|lane|ln\.?|way|court|ct\.?)\b",
    re.IGNORECASE,
)


def assess_local_relevance(evidence_texts: list[tuple[str, str]]) -> LocalRelevanceObservation:
    """``evidence_texts`` is a list of (source_url_or_field_name, text) pairs
    drawn only from evidence already marked verified by an adapter, manual
    import, or fetched page — never from an unverified or blocked source.
    """

    matched: list[str] = []
    reasons: list[str] = []
    negative_hit = None

    for source, text in evidence_texts:
        if not text:
            continue
        lowered = text.lower()
        # Remove negative-phrase spans before positive-keyword matching so a
        # phrase like "no local pickup" cannot also register as a positive
        # "local pickup" match merely because it contains that substring.
        positive_scan_text = lowered
        for phrase in _NEGATIVE_PHRASES:
            if phrase in lowered:
                negative_hit = (source, phrase)
                positive_scan_text = positive_scan_text.replace(phrase, " ")
        for keyword in _POSITIVE_KEYWORDS:
            if keyword in positive_scan_text and keyword not in matched:
                matched.append(keyword)
                reasons.append(f"found '{keyword}' in evidence from {source}")
        if _ADDRESS_RE.search(text) and "street-address pattern" not in matched:
            matched.append("street-address pattern")
            reasons.append(f"found a street-address-like pattern in evidence from {source}")

    if matched:
        return LocalRelevanceObservation(
            status=VerificationStatus.VERIFIED_TRUE,
            matched_signals=tuple(matched),
            reasons=tuple(reasons),
        )

    if negative_hit is not None:
        source, phrase = negative_hit
        return LocalRelevanceObservation(
            status=VerificationStatus.VERIFIED_FALSE,
            matched_signals=(),
            reasons=(f"found explicit online-only/no-physical-presence statement '{phrase}' in evidence from {source}",),
        )

    return LocalRelevanceObservation(
        status=VerificationStatus.UNKNOWN,
        matched_signals=(),
        reasons=("no local/physical relevance signal and no explicit online-only statement found in supplied evidence",),
    )
