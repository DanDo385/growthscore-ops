from __future__ import annotations

from ..contracts import AdapterMode, AdapterResult, CapabilityDeclaration, SignalType, SourcePlatform
from .base import PlatformAdapter
from .common import normalize_payload

COLLECTOR_VERSION = "0.1.0"

_COUNT_SIGNAL_MAP = {
    "follower_count": (SignalType.FOLLOWER_COUNT, "followers"),
    "engagement_rate": (SignalType.ENGAGEMENT_RATE, "ratio"),
}


class InstagramAdapter(PlatformAdapter):
    platform = SourcePlatform.INSTAGRAM

    def capability_declaration(self) -> CapabilityDeclaration:
        return CapabilityDeclaration(
            platform=self.platform,
            status="UNVERIFIED",
            doc_url="https://developers.facebook.com/docs/instagram-platform",
            note=(
                "Meta's Instagram Graph API (developers.facebook.com) is the "
                "only supported programmatic access path as of this session's "
                "live documentation lookup; the Basic Display API has been shut "
                "down. The Graph API is scoped to Business/Creator accounts that "
                "have connected their own account through Meta App Review, not "
                "arbitrary third-party lookup of another account's public "
                "follower count or engagement rate. Whether any authorized path "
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
