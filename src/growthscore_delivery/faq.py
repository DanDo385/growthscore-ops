"""Deterministic approved-answer FAQ matcher.

This is the "answer only from approved configured content" contract: every
possible result is either the id of a configured faq entry or ``None``
(meaning: show the configured human-handoff message). The function never
constructs new text. The generated site's client-side widget (see
``build.py`` / assets/faq.js) implements the identical three-tier algorithm
so the deployed behavior matches what is unit tested here.
"""

from __future__ import annotations

from dataclasses import dataclass


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


@dataclass(frozen=True)
class FaqMatch:
    status: str  # "matched" | "ambiguous" | "no_match"
    entry_id: str | None


def match_question(query: str, faq_entries: list[dict]) -> FaqMatch:
    """Match a free-text query against configured FAQ entries.

    Tier 1: exact match against a question or an alias (case/whitespace
    insensitive) — validation guarantees questions and aliases are unique
    across the list, so this can match at most one entry.

    Tier 2: substring match between the normalized query and each entry's
    aliases (either direction), collected across all entries. Exactly one
    distinct matching entry is a match; more than one is ambiguous.

    No match at either tier returns "no_match", which callers must render
    as the configured human-handoff message, never a synthesized answer.
    """
    norm_query = normalize(query)
    if not norm_query:
        return FaqMatch("no_match", None)

    for entry in faq_entries:
        if normalize(entry["question"]) == norm_query:
            return FaqMatch("matched", entry["id"])
        for alias in entry.get("aliases", []):
            if normalize(alias) == norm_query:
                return FaqMatch("matched", entry["id"])

    candidates: list[str] = []
    for entry in faq_entries:
        haystacks = [normalize(entry["question"]), *[normalize(a) for a in entry.get("aliases", [])]]
        hit = any(norm_query in h or h in norm_query for h in haystacks if h)
        if hit:
            candidates.append(entry["id"])

    distinct = sorted(set(candidates))
    if len(distinct) == 1:
        return FaqMatch("matched", distinct[0])
    if len(distinct) > 1:
        return FaqMatch("ambiguous", None)
    return FaqMatch("no_match", None)
