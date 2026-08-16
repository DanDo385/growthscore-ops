from __future__ import annotations

from ..contracts import AdapterMode, AdapterResult, CapabilityDeclaration, SignalType, SourcePlatform
from .base import PlatformAdapter
from .common import normalize_payload

COLLECTOR_VERSION = "0.1.0"

_COUNT_SIGNAL_MAP = {
    "follower_count": (SignalType.FOLLOWER_COUNT, "followers"),
    "engagement_rate": (SignalType.ENGAGEMENT_RATE, "ratio"),
}


class TikTokAdapter(PlatformAdapter):
    platform = SourcePlatform.TIKTOK

    def capability_declaration(self) -> CapabilityDeclaration:
        return CapabilityDeclaration(
            platform=self.platform,
            status="UNVERIFIED",
            doc_url="https://developers.tiktok.com/",
            note=(
                "TikTok for Developers (developers.tiktok.com) exists with a "
                "Display API, confirmed by live documentation lookup in this "
                "session. The Display API is explicitly documented there as "
                "letting a user access their own authorized account data, not "
                "for reading arbitrary third-party accounts' public follower "
                "counts or engagement rates. Whether a distinct authorized path "
                "exists for this system's use case is not confirmed, and no "
                "network client is implemented; use fixture or manual_import mode."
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
