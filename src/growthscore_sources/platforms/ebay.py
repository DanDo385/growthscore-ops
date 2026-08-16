from __future__ import annotations

from ..contracts import AdapterMode, AdapterResult, CapabilityDeclaration, SignalType, SourcePlatform
from .base import PlatformAdapter
from .common import normalize_payload

COLLECTOR_VERSION = "0.1.0"

_COUNT_SIGNAL_MAP = {
    "feedback_score": (SignalType.REVIEW_COUNT, "feedback_count"),
    "sales_count": (SignalType.SALES_COUNT, "items_sold"),
    "follower_count": (SignalType.FOLLOWER_COUNT, "followers"),
}


class EbayAdapter(PlatformAdapter):
    platform = SourcePlatform.EBAY

    def capability_declaration(self) -> CapabilityDeclaration:
        return CapabilityDeclaration(
            platform=self.platform,
            status="UNVERIFIED",
            doc_url="https://developer.ebay.com/",
            note=(
                "The eBay Developers Program (developer.ebay.com) exists with "
                "REST Buy/Sell/Analytics APIs, confirmed by live documentation "
                "lookup in this session, and requires free registration with "
                "roughly one business day of approval. Which specific endpoint "
                "(if any) exposes a seller's public feedback score, item-sold "
                "count, or follower count without seller-account authorization, "
                "and current rate limits, are not confirmed against the live API "
                "reference in this repository. No network client is implemented; "
                "use fixture or manual_import mode until confirmed."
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
