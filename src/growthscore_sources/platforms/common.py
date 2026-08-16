"""Shared normalization logic for fixture/manual-import platform payloads.

Every platform adapter accepts the same payload shape so that fixture files
and manual JSON/CSV imports are easy to author and diff across platforms:

    {
      "source_external_id": "...",        # optional
      "handle_or_shop_url": "...",        # required
      "display_name": "...",              # optional
      "observed_at": "2026-08-10T12:00:00Z",  # required, ISO 8601
      "source_url": "...",                # optional, defaults to handle_or_shop_url
      "collection_method": "manual_observation",  # optional override
      "verification_status": "verified_true",     # optional default for all fields below
      "profile": {
        "bio_text": "...",                # optional free text (may include local signals)
        "links": ["https://..."]          # optional list of URLs found in profile/bio
      },
      "counts": {
        "sales_count": 482,               # or {"value": 482, "verification_status": "partial"}
        "review_count": 120,
        "follower_count": null
      }
    }

Any count field absent or null produces no momentum observation (never a
fabricated zero). Any field carrying an explicit blocker note is passed
through as a structured blocker rather than silently dropped.
"""

from __future__ import annotations

from typing import Any

from ..contracts import (
    AdapterMode,
    AdapterResult,
    Blocker,
    CollectionMethod,
    Evidence,
    MomentumObservation,
    ProspectIdentity,
    SignalType,
    SourcePlatform,
    VerificationStatus,
)

_MODE_DEFAULT_METHOD = {
    AdapterMode.FIXTURE: CollectionMethod.FIXTURE,
    AdapterMode.MANUAL_IMPORT: CollectionMethod.IMPORT,
}


def _resolve_field(raw: Any, default_status: VerificationStatus) -> tuple[Any, VerificationStatus]:
    if isinstance(raw, dict) and "value" in raw:
        status = raw.get("verification_status")
        return raw["value"], VerificationStatus(status) if status else default_status
    return raw, default_status


def normalize_payload(
    *,
    platform: SourcePlatform,
    payload: dict,
    mode: AdapterMode,
    count_signal_map: dict[str, tuple[SignalType, str]],
    collector_version: str,
) -> AdapterResult:
    if not payload.get("handle_or_shop_url"):
        raise ValueError("payload.handle_or_shop_url is required")
    if not payload.get("observed_at"):
        raise ValueError("payload.observed_at is required")

    observed_at = payload["observed_at"]
    source_url = payload.get("source_url") or payload["handle_or_shop_url"]
    collection_method = CollectionMethod(
        payload.get("collection_method") or _MODE_DEFAULT_METHOD[mode].value
    )
    default_status = VerificationStatus(payload.get("verification_status") or "verified_true")

    identity = ProspectIdentity(
        source_platform=platform,
        handle_or_shop_url=payload["handle_or_shop_url"],
        display_name=payload.get("display_name"),
        source_external_id=payload.get("source_external_id"),
    )

    evidence: list[Evidence] = []
    momentum: list[MomentumObservation] = []
    blockers: list[Blocker] = []

    profile = payload.get("profile") or {}
    for field_name in ("bio_text", "links"):
        if profile.get(field_name) is None:
            continue
        value, status = _resolve_field(profile[field_name], default_status)
        evidence.append(
            Evidence(
                field_name=f"profile_{field_name}",
                observed_value=value,
                verification_status=status,
                source_url=source_url,
                source_platform=platform,
                collection_method=collection_method,
                observed_at=observed_at,
                excerpt=(value if isinstance(value, str) else None),
                collector_version=collector_version,
            )
        )

    counts = payload.get("counts") or {}
    for field_name, raw in counts.items():
        if raw is None:
            continue
        if field_name not in count_signal_map:
            continue
        signal_type, unit = count_signal_map[field_name]
        value, status = _resolve_field(raw, default_status)

        count_evidence = Evidence(
            field_name=field_name,
            observed_value=value,
            verification_status=status,
            source_url=source_url,
            source_platform=platform,
            collection_method=collection_method,
            observed_at=observed_at,
            collector_version=collector_version,
        )
        evidence.append(count_evidence)

        momentum.append(
            MomentumObservation(
                platform=platform,
                signal_type=signal_type,
                value=float(value),
                unit=unit,
                is_velocity=False,
                verification_status=status,
                observed_at=observed_at,
                evidence_id=count_evidence.id,
            )
        )

    for raw_blocker in payload.get("blockers") or []:
        blockers.append(
            Blocker(
                code=raw_blocker["code"],
                message=raw_blocker["message"],
                recommended_alternative=raw_blocker.get("recommended_alternative", ""),
                doc_url=raw_blocker.get("doc_url"),
            )
        )

    return AdapterResult(
        mode=mode,
        prospect_identity=identity,
        evidence=evidence,
        momentum_observations=momentum,
        blockers=blockers,
        source_policy_note=payload.get("source_policy_note", ""),
    )
