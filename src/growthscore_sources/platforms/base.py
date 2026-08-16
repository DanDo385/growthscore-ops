"""Shared base class for independently runnable platform adapters.

Every platform module (etsy, whatnot, ebay, instagram, tiktok) subclasses
``PlatformAdapter`` and implements the three collection modes named in
SYSTEM_SPEC.md section 7: fixture, manual_import, and official_api (which is
disabled everywhere in this lane; see docs/PLATFORM_ACCESS_MATRIX.md).
"""

from __future__ import annotations

import csv
import io
import json
from abc import ABC, abstractmethod
from typing import Any

from ..contracts import (
    AdapterMode,
    AdapterResult,
    CapabilityDeclaration,
    SourcePlatform,
    authorized_source_unavailable,
)

_CSV_TOP_LEVEL_KEYS = {
    "handle_or_shop_url",
    "display_name",
    "source_external_id",
    "observed_at",
    "source_url",
    "collection_method",
    "verification_status",
    "source_policy_note",
}


def _flatten_csv_row_to_payload(row: dict) -> dict:
    """Convert one flat CSV row into the nested payload shape ``common.
    normalize_payload`` expects (``profile.bio_text``, ``profile.links``,
    ``counts.<field>``).

    CSV cannot represent nested structures directly, so an operator-authored
    manual-import CSV uses flat column headers: the top-level identity
    columns listed in ``_CSV_TOP_LEVEL_KEYS``, ``profile_bio_text``,
    ``profile_links`` (pipe-``|``-separated URLs), and any other column name
    is treated as a count field (e.g. a ``sales_count`` column). Blank cells
    are treated as not-provided, never as a fabricated zero or empty string.
    """

    payload: dict = {}
    profile: dict = {}
    counts: dict = {}

    for key, raw_value in row.items():
        if raw_value is None:
            continue
        value = raw_value.strip()
        if value == "":
            continue

        if key in _CSV_TOP_LEVEL_KEYS:
            payload[key] = value
        elif key == "profile_bio_text":
            profile["bio_text"] = value
        elif key == "profile_links":
            profile["links"] = [link.strip() for link in value.split("|") if link.strip()]
        else:
            counts[key] = value

    if profile:
        payload["profile"] = profile
    if counts:
        payload["counts"] = counts

    return payload


class PlatformAdapter(ABC):
    """Base class for a single-platform source adapter.

    Subclasses do not perform any network I/O in this lane. ``fetch_official``
    always returns an AUTHORIZED_SOURCE_UNAVAILABLE blocker because no
    network client is enabled (see class docstring above).
    """

    platform: SourcePlatform

    @abstractmethod
    def capability_declaration(self) -> CapabilityDeclaration:
        """Describe current official-API capability for this platform."""

    @abstractmethod
    def parse_fixture(self, fixture: dict) -> AdapterResult:
        """Normalize a fixture payload (already-loaded dict) into an AdapterResult."""

    @abstractmethod
    def parse_manual_import(self, record: dict) -> AdapterResult:
        """Normalize one manually-imported record (already-loaded dict) into
        an AdapterResult. The record originates from an operator-supplied
        JSON or CSV export, never from an automated fetch.
        """

    def load_fixture_file(self, path: str) -> AdapterResult:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        return self.parse_fixture(payload)

    def load_manual_import(self, data: str | bytes, fmt: str) -> list[AdapterResult]:
        """Load a manual JSON or CSV import payload (already read into memory,
        not fetched by this method) and return one AdapterResult per record.
        """

        if fmt == "json":
            payload = json.loads(data)
            records = payload if isinstance(payload, list) else [payload]
        elif fmt == "csv":
            text = data.decode("utf-8") if isinstance(data, bytes) else data
            records = [
                _flatten_csv_row_to_payload(row) for row in csv.DictReader(io.StringIO(text))
            ]
        else:
            raise ValueError(f"unsupported manual import format: {fmt!r}")

        return [self.parse_manual_import(record) for record in records]

    def fetch_official(self, **kwargs: Any) -> AdapterResult:
        """Official-API collection. Always disabled in this lane: no network
        client is wired up because current official API behavior for this
        platform has not been confirmed against live documentation from
        within this repository (see docs/PLATFORM_ACCESS_MATRIX.md).
        """

        declaration = self.capability_declaration()
        blocker = authorized_source_unavailable(
            message=(
                f"Official API network client for {self.platform.value} is "
                "disabled in this lane. Capability status: "
                f"{declaration.status}."
            ),
            recommended_alternative=(
                "Use fixture or manual_import mode, or confirm current "
                f"official API scopes/credentials against {declaration.doc_url} "
                "and wire up a reviewed network client outside this lane."
            ),
            doc_url=declaration.doc_url,
        )
        return AdapterResult(
            mode=AdapterMode.OFFICIAL_API,
            prospect_identity=None,
            blockers=[blocker],
            source_policy_note=declaration.note,
            capability_declaration=declaration,
        )
