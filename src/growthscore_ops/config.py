"""Runtime configuration read from the environment."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.environ.get("DATABASE_URL", "sqlite:///./growthscore_ops.db")
    )
    # Evidence older than this many days is treated as stale by the scoring engine,
    # independent of whatever verification_status the collector originally recorded.
    evidence_freshness_days: int = field(
        default_factory=lambda: int(os.environ.get("EVIDENCE_FRESHNESS_DAYS", "30"))
    )
    # A completed scan older than this blocks publication (section 4: "scan age
    # within configured freshness limits").
    scan_freshness_days: int = field(
        default_factory=lambda: int(os.environ.get("SCAN_FRESHNESS_DAYS", "30"))
    )
    publication_min_coverage: float = field(
        default_factory=lambda: float(os.environ.get("PUBLICATION_MIN_COVERAGE", "0.70"))
    )
    high_intent_min_coverage: float = field(
        default_factory=lambda: float(os.environ.get("HIGH_INTENT_MIN_COVERAGE", "0.80"))
    )
    high_intent_top_priority_fraction: float = field(
        default_factory=lambda: float(
            os.environ.get("HIGH_INTENT_TOP_PRIORITY_FRACTION", "0.10")
        )
    )
    high_intent_momentum_percentile: float = field(
        default_factory=lambda: float(
            os.environ.get("HIGH_INTENT_MOMENTUM_PERCENTILE", "0.80")
        )
    )
    worker_batch_size: int = field(
        default_factory=lambda: int(os.environ.get("WORKER_BATCH_SIZE", "25"))
    )


def get_settings() -> Settings:
    return Settings()
