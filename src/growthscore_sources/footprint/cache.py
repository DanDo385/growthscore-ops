"""Cache interface for fetched pages.

Kept intentionally storage-agnostic: this lane does not implement the core
database, so the default cache is process-memory only. The core lane can
provide a persistent implementation of the same protocol.
"""

from __future__ import annotations

from typing import Protocol


class PageCache(Protocol):
    def get(self, url: str) -> dict | None:
        ...

    def set(self, url: str, value: dict) -> None:
        ...


class InMemoryPageCache:
    def __init__(self) -> None:
        self._store: dict[str, dict] = {}

    def get(self, url: str) -> dict | None:
        return self._store.get(url)

    def set(self, url: str, value: dict) -> None:
        self._store[url] = value
