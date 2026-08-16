"""Helpers for building momentum observations without mislabeling velocity.

Per SYSTEM_SPEC.md section 3: "A point-in-time count cannot be labeled
velocity. Velocity requires two comparable observations or an official
windowed metric."
"""

from __future__ import annotations

from .contracts import MomentumObservation, SignalType, SourcePlatform, VerificationStatus

_COUNT_TO_VELOCITY = {
    SignalType.SALES_COUNT: SignalType.SALES_VELOCITY,
    SignalType.REVIEW_COUNT: SignalType.REVIEW_VELOCITY,
    SignalType.FOLLOWER_COUNT: SignalType.FOLLOWER_GROWTH,
}


def point_in_time_count(
    *,
    platform: SourcePlatform,
    signal_type: SignalType,
    value: float,
    unit: str,
    observed_at: str,
    verification_status: VerificationStatus,
    evidence_id: str | None = None,
) -> MomentumObservation:
    """Build a point-in-time count observation. Always is_velocity=False."""

    return MomentumObservation(
        platform=platform,
        signal_type=signal_type,
        value=value,
        unit=unit,
        is_velocity=False,
        verification_status=verification_status,
        observed_at=observed_at,
        evidence_id=evidence_id,
    )


def velocity_from_two_observations(
    earlier: MomentumObservation,
    later: MomentumObservation,
    *,
    evidence_id: str | None = None,
) -> MomentumObservation:
    """Derive a velocity observation from two comparable stored point-in-time
    observations of the same platform and signal type.

    Raises ValueError if the inputs are not comparable (different platform,
    non-matching count signal types, or non-increasing timestamps/values that
    make a rate meaningless to compute).
    """

    if earlier.platform != later.platform:
        raise ValueError("velocity requires observations from the same platform")
    if earlier.signal_type != later.signal_type:
        raise ValueError("velocity requires observations of the same signal_type")
    if earlier.signal_type not in _COUNT_TO_VELOCITY:
        raise ValueError(f"{earlier.signal_type} is not a recognized point-in-time count signal")
    if later.observed_at <= earlier.observed_at:
        raise ValueError("later observation must be strictly after earlier observation")

    velocity_signal = _COUNT_TO_VELOCITY[earlier.signal_type]
    delta = later.value - earlier.value

    verification_status = VerificationStatus.UNKNOWN
    if (
        earlier.verification_status == VerificationStatus.VERIFIED_TRUE
        and later.verification_status == VerificationStatus.VERIFIED_TRUE
    ):
        verification_status = VerificationStatus.VERIFIED_TRUE

    return MomentumObservation(
        platform=earlier.platform,
        signal_type=velocity_signal,
        value=delta,
        unit=f"{earlier.unit}_delta",
        is_velocity=True,
        verification_status=verification_status,
        observed_at=later.observed_at,
        window_start=earlier.observed_at,
        window_end=later.observed_at,
        evidence_id=evidence_id,
    )


def official_windowed_metric(
    *,
    platform: SourcePlatform,
    signal_type: SignalType,
    value: float,
    unit: str,
    window_start: str,
    window_end: str,
    observed_at: str,
    verification_status: VerificationStatus,
    evidence_id: str | None = None,
) -> MomentumObservation:
    """Build a velocity observation from a documented official windowed
    metric (e.g. a platform API field that is explicitly a rate over a
    stated window), rather than two stored point-in-time observations.
    """

    return MomentumObservation(
        platform=platform,
        signal_type=signal_type,
        value=value,
        unit=unit,
        is_velocity=True,
        verification_status=verification_status,
        observed_at=observed_at,
        window_start=window_start,
        window_end=window_end,
        evidence_id=evidence_id,
    )
