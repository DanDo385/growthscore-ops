"""Prohibited-claim detection for report text.

Enforces DECISIONS.md ("Claims and marketing") and docs/SYSTEM_SPEC.md
section 10 ("must never generate dollar impact from public scan data"):
no dollar-impact figures, no guarantees, no causal traffic/revenue/
conversion/ROI claims from public observation data.

This module contains no LLM calls and no network calls. It is a pure
regex/string scanner over text that is about to be placed in a report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Explicit phrase bans from DECISIONS.md "Claims and marketing".
_BANNED_PHRASES = (
    "revenue you are losing",
    "revenue you're losing",
    "traffic you are losing",
    "traffic you're losing",
    "guaranteed growth",
    "money left on the table",
)

_DOLLAR_AMOUNT_RE = re.compile(r"\$\s?\d")
_GUARANTEE_RE = re.compile(r"\bguarantee[ds]?\b", re.IGNORECASE)
_ROI_RE = re.compile(r"\bROI\b")
_RETURN_ON_INVESTMENT_RE = re.compile(r"\breturn on investment\b", re.IGNORECASE)

# A "does not guarantee" / "is not a ... guarantee" disclaimer is the opposite
# of a guarantee claim, so it must not trip the scanner. Look back a few words
# for an explicit negation before flagging a "guarantee" match.
_NEGATION_WORDS = {"not", "no", "n't", "never", "without"}
_NEGATION_LOOKBACK_CHARS = 40


def _is_negated_guarantee(text: str, match_start: int) -> bool:
    window = text[max(0, match_start - _NEGATION_LOOKBACK_CHARS) : match_start]
    tokens = re.findall(r"[A-Za-z']+", window.lower())
    return any(token in _NEGATION_WORDS or token.endswith("n't") for token in tokens)

# Causal claim detection: a causal verb near a financial/traffic/conversion
# noun, in either order, within a bounded window. Public scan data supports
# only observed-fact + mechanism language, never a causal outcome claim.
_CAUSAL_VERBS = (
    "increase",
    "increases",
    "increased",
    "boost",
    "boosts",
    "boosted",
    "drive",
    "drives",
    "drove",
    "grow",
    "grows",
    "grew",
    "improve",
    "improves",
    "improved",
    "generate",
    "generates",
    "generated",
    "recover",
    "recovers",
    "recovered",
    "maximize",
    "maximizes",
    "maximized",
)
_IMPACT_NOUNS = (
    "revenue",
    "sales",
    "traffic",
    "conversion",
    "conversions",
    "conversion rate",
    "profit",
    "profits",
)
_CAUSAL_VERB_RE = re.compile(r"\b(" + "|".join(_CAUSAL_VERBS) + r")\b", re.IGNORECASE)
_IMPACT_NOUN_RE = re.compile(r"\b(" + "|".join(_IMPACT_NOUNS) + r")\b", re.IGNORECASE)
_CAUSAL_WINDOW_CHARS = 60


@dataclass(frozen=True)
class ClaimViolation:
    token: str
    reason: str


def find_prohibited_claims(text: str) -> list[ClaimViolation]:
    """Scan free text for unsupported dollar-impact, guarantee, or causal claims.

    Returns an empty list when the text is clean.
    """
    if not text:
        return []

    violations: list[ClaimViolation] = []
    lowered = text.lower()

    for phrase in _BANNED_PHRASES:
        if phrase in lowered:
            violations.append(ClaimViolation(token=phrase, reason="banned phrase"))

    for match in _DOLLAR_AMOUNT_RE.finditer(text):
        violations.append(ClaimViolation(token=match.group(0), reason="unsupported dollar impact"))

    for match in _GUARANTEE_RE.finditer(text):
        if _is_negated_guarantee(text, match.start()):
            continue
        violations.append(ClaimViolation(token=match.group(0), reason="guarantee claim"))

    for match in _ROI_RE.finditer(text):
        violations.append(ClaimViolation(token=match.group(0), reason="ROI claim without private analytics baseline"))

    for match in _RETURN_ON_INVESTMENT_RE.finditer(text):
        violations.append(
            ClaimViolation(token=match.group(0), reason="ROI claim without private analytics baseline")
        )

    for verb_match in _CAUSAL_VERB_RE.finditer(text):
        window_start = max(0, verb_match.start() - _CAUSAL_WINDOW_CHARS)
        window_end = min(len(text), verb_match.end() + _CAUSAL_WINDOW_CHARS)
        window = text[window_start:window_end]
        noun_match = _IMPACT_NOUN_RE.search(window)
        if noun_match:
            violations.append(
                ClaimViolation(
                    token=f"{verb_match.group(0)} ... {noun_match.group(0)}",
                    reason="causal traffic/revenue/conversion claim from public scan data",
                )
            )

    return violations


class ProhibitedClaimError(ValueError):
    def __init__(self, violations: list[ClaimViolation], source: str):
        self.violations = violations
        self.source = source
        detail = "; ".join(f"{v.token!r} ({v.reason})" for v in violations)
        super().__init__(f"prohibited claim content in {source}: {detail}")


def assert_no_prohibited_claims(text: str, source: str) -> None:
    violations = find_prohibited_claims(text)
    if violations:
        raise ProhibitedClaimError(violations, source)
