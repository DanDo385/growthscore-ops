from __future__ import annotations

from ..contracts import AdapterMode, AdapterResult, CapabilityDeclaration, SignalType, SourcePlatform
from .base import PlatformAdapter
from .common import normalize_payload

COLLECTOR_VERSION = "0.1.0"

_COUNT_SIGNAL_MAP = {
    "sales_count": (SignalType.SALES_COUNT, "items_sold"),
    "review_count": (SignalType.REVIEW_COUNT, "reviews"),
    "follower_count": (SignalType.FOLLOWER_COUNT, "followers"),
}


class EtsyAdapter(PlatformAdapter):
    platform = SourcePlatform.ETSY

    def capability_declaration(self) -> CapabilityDeclaration:
        return CapabilityDeclaration(
            platform=self.platform,
            status="UNVERIFIED",
            doc_url="https://developers.etsy.com/documentation/",
            note=(
                "Etsy Open API v3 (developers.etsy.com) exists and uses OAuth 2.0, "
                "confirmed by live documentation lookup in this session. Whether a "
                "shop-scoped or public endpoint exposes per-shop sales/review/"
                "follower counts without seller-account authorization, and current "
                "rate limits, are not confirmed against the live API reference in "
                "this repository. No network client is implemented; use fixture "
                "or manual_import mode until confirmed."
            ),
        )

    def parse_fixture(self, fixture: dict) -> AdapterResult:
        return normalize_payload(
            platform=self.platform,
            payload=fixture,
            mode=AdapterMode.FIXTURE,
            count_signal_map=_COUNT_SIGNAL_MAP,
            collector_version=COLLECTOR_VERSION,
        )

    def parse_manual_import(self, record: dict) -> AdapterResult:
        return normalize_payload(
            platform=self.platform,
            payload=record,
            mode=AdapterMode.MANUAL_IMPORT,
            count_signal_map=_COUNT_SIGNAL_MAP,
            collector_version=COLLECTOR_VERSION,
        )
