"""Client-report metrics template.

Supports exactly three configured client-report metrics per prompts
claude-reports.md ("Client metrics template"). Each metric must define
source, formula, period, owner, and verification status. More or fewer
than three is rejected.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import REQUIRED_STATES

REQUIRED_METRIC_COUNT = 3

ALLOWED_PERIODS = frozenset({"weekly", "monthly", "quarterly"})


class MetricsValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ClientMetric:
    name: str
    source: str
    formula: str
    period: str
    owner: str
    verification_status: str

    def __post_init__(self):
        for field_name in ("name", "source", "formula", "period", "owner", "verification_status"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise MetricsValidationError(f"client metric field {field_name!r} must be a non-empty string")
        if self.period not in ALLOWED_PERIODS:
            raise MetricsValidationError(f"period must be one of {sorted(ALLOWED_PERIODS)}, got {self.period!r}")
        if self.verification_status not in REQUIRED_STATES:
            raise MetricsValidationError(
                f"verification_status must be one of {sorted(REQUIRED_STATES)}, got {self.verification_status!r}"
            )

    @staticmethod
    def from_dict(data: dict) -> ClientMetric:
        if not isinstance(data, dict):
            raise MetricsValidationError("metric entry must be an object")
        try:
            return ClientMetric(
                name=data["name"],
                source=data["source"],
                formula=data["formula"],
                period=data["period"],
                owner=data["owner"],
                verification_status=data["verification_status"],
            )
        except KeyError as exc:
            raise MetricsValidationError(f"metric entry missing required field: {exc}") from exc


@dataclass(frozen=True)
class ClientMetricsTemplate:
    client_id: str
    metrics: tuple[ClientMetric, ...]

    def __post_init__(self):
        if not isinstance(self.client_id, str) or not self.client_id.strip():
            raise MetricsValidationError("client_id must be a non-empty string")
        if len(self.metrics) != REQUIRED_METRIC_COUNT:
            raise MetricsValidationError(
                f"exactly {REQUIRED_METRIC_COUNT} client-report metrics are required, got {len(self.metrics)}"
            )
        names = [m.name for m in self.metrics]
        if len(set(names)) != len(names):
            raise MetricsValidationError(f"metric names must be unique, got {names}")

    @staticmethod
    def from_dict(data: dict) -> ClientMetricsTemplate:
        if not isinstance(data, dict):
            raise MetricsValidationError("client metrics template must be an object")
        raw_metrics = data.get("metrics")
        if not isinstance(raw_metrics, list):
            raise MetricsValidationError("'metrics' must be a list")
        metrics = tuple(ClientMetric.from_dict(m) for m in raw_metrics)
        return ClientMetricsTemplate(client_id=data.get("client_id"), metrics=metrics)
