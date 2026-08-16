"""Google Business Profile status: authorized provider or manual evidence only.

Scraping Google Maps/GBP pages is explicitly prohibited (SYSTEM_SPEC.md
section 8, lane B brief ToS boundary). This module never fetches a GBP or
Maps URL. ``GBPProvider`` is a placeholder interface for a future,
separately-reviewed authorized integration (e.g. the Google Business Profile
API with credentials supplied outside this repository); no implementation of
it exists here.
"""

from __future__ import annotations

from typing import Protocol

from ..contracts import VerificationStatus
from .models import GBPObservation


class GBPProvider(Protocol):
    """Placeholder for a future authorized GBP lookup integration. Not
    implemented in this lane.
    """

    def lookup(self, query: dict) -> GBPObservation | None:
        ...


def build_gbp_observation(
    *,
    local_relevance_status: VerificationStatus,
    observation: GBPObservation | None,
) -> GBPObservation:
    """Combine a GBP observation (from an authorized provider or manual
    evidence only) with local/physical relevance status.

    A GBP absence may only be reported as verified_false when local/physical
    relevance is itself verified_true AND the absence came from an
    authorized source. Otherwise a claimed absence is downgraded to unknown
    so it is never presented as a verified gap without both conditions.
    """

    if observation is None:
        return GBPObservation(
            status=VerificationStatus.UNKNOWN,
            source=None,
            note="no authorized GBP provider result or manual observation supplied",
        )

    if observation.status == VerificationStatus.VERIFIED_FALSE:
        if local_relevance_status != VerificationStatus.VERIFIED_TRUE:
            return GBPObservation(
                status=VerificationStatus.UNKNOWN,
                source=observation.source,
                note=(
                    "GBP absence cannot be reported without verified local/physical "
                    "relevance; downgraded from verified_false to unknown"
                ),
            )

    return observation
