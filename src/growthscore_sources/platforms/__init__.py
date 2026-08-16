from __future__ import annotations

from ..contracts import SourcePlatform
from .base import PlatformAdapter
from .ebay import EbayAdapter
from .etsy import EtsyAdapter
from .instagram import InstagramAdapter
from .tiktok import TikTokAdapter
from .whatnot import WhatnotAdapter

ADAPTERS: dict[SourcePlatform, type[PlatformAdapter]] = {
    SourcePlatform.ETSY: EtsyAdapter,
    SourcePlatform.WHATNOT: WhatnotAdapter,
    SourcePlatform.EBAY: EbayAdapter,
    SourcePlatform.INSTAGRAM: InstagramAdapter,
    SourcePlatform.TIKTOK: TikTokAdapter,
}


def get_adapter(platform: SourcePlatform) -> PlatformAdapter:
    return ADAPTERS[platform]()


__all__ = [
    "PlatformAdapter",
    "EtsyAdapter",
    "WhatnotAdapter",
    "EbayAdapter",
    "InstagramAdapter",
    "TikTokAdapter",
    "ADAPTERS",
    "get_adapter",
]
