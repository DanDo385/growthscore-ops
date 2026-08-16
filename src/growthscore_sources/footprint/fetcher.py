"""Bounded, safe page fetching for reverse-footprint analysis.

Constraints enforced here (SYSTEM_SPEC.md section 8, lane B brief):

- bounded redirects, timeout, response size, and content-type
- identifying user agent
- SSRF guard against localhost/link-local/private IPs/non-HTTP(S)/credential URLs
- explicit robots/terms policy, default deny when unresolved
- no forms are ever submitted (this module only issues GET requests)
- a cache interface so repeat calls do not re-fetch

The default transport used in tests (``StaticTransport``) never touches the
network. ``UrllibTransport`` is a real network client but is not exercised
by any default test and is not wired into any adapter's ``fetch_official``.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from ..util.robots import FetchPolicy
from ..util.ssrf_guard import UnsafeURLError, check_url_is_safe
from .cache import InMemoryPageCache, PageCache
from .models import FetchOutcome

DEFAULT_USER_AGENT = "GrowthScoreOpsBot/0.1 (+https://growthscore.ops/bot)"
DEFAULT_TIMEOUT_SECONDS = 8.0
DEFAULT_MAX_BYTES = 2_000_000
DEFAULT_MAX_REDIRECTS = 3
ALLOWED_CONTENT_TYPES = ("text/html", "application/xhtml+xml")


@dataclass(frozen=True)
class RawResponse:
    status_code: int
    content_type: str | None
    body: bytes
    redirect_to: str | None = None


class Transport(Protocol):
    def get(self, url: str, *, timeout: float, max_bytes: int, user_agent: str) -> RawResponse:
        ...


class StaticTransport:
    """Test-only transport backed by an in-memory URL -> RawResponse map.
    Never performs network I/O.
    """

    def __init__(self, responses: dict[str, RawResponse]) -> None:
        self._responses = responses

    def get(self, url: str, *, timeout: float, max_bytes: int, user_agent: str) -> RawResponse:
        if url not in self._responses:
            raise urllib.error.URLError(f"no fixture response registered for {url}")
        return self._responses[url]


class _RedirectSignal(Exception):
    def __init__(self, code: int, location: str) -> None:
        self.code = code
        self.location = location


class _NoFollowRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        raise _RedirectSignal(code, newurl)


class UrllibTransport:
    """Real HTTP transport. Not used by any default test or adapter path in
    this lane; provided so a reviewed integration can enable it later
    without redesigning the fetcher's safety boundary.
    """

    def get(self, url: str, *, timeout: float, max_bytes: int, user_agent: str) -> RawResponse:
        opener = urllib.request.build_opener(_NoFollowRedirectHandler)
        request = urllib.request.Request(url, headers={"User-Agent": user_agent})
        try:
            with opener.open(request, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type")
                body = response.read(max_bytes + 1)
                return RawResponse(
                    status_code=response.status,
                    content_type=content_type,
                    body=body,
                )
        except _RedirectSignal as signal:
            return RawResponse(
                status_code=signal.code,
                content_type=None,
                body=b"",
                redirect_to=signal.location,
            )


class BoundedFetcher:
    def __init__(
        self,
        transport: Transport,
        *,
        policy: FetchPolicy,
        cache: PageCache | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_bytes: int = DEFAULT_MAX_BYTES,
        max_redirects: int = DEFAULT_MAX_REDIRECTS,
        user_agent: str = DEFAULT_USER_AGENT,
        allowed_content_types: tuple = ALLOWED_CONTENT_TYPES,
    ) -> None:
        self._transport = transport
        self._policy = policy
        self._cache = cache if cache is not None else InMemoryPageCache()
        self._timeout = timeout
        self._max_bytes = max_bytes
        self._max_redirects = max_redirects
        self._user_agent = user_agent
        self._allowed_content_types = allowed_content_types

    def fetch(self, url: str, *, fetched_at: str) -> tuple[FetchOutcome, str | None]:
        cached = self._cache.get(url)
        if cached is not None:
            return FetchOutcome(**cached["outcome"]), cached["body"]

        try:
            check_url_is_safe(url)
        except UnsafeURLError as exc:
            outcome = FetchOutcome(
                url=url, outcome="unsafe", http_status=None,
                error_code=str(exc), fetched_at=fetched_at,
            )
            return outcome, None

        if not self._policy.is_allowed(url):
            outcome = FetchOutcome(
                url=url, outcome="policy_denied", http_status=None,
                error_code="ROBOTS_OR_TERMS_POLICY_DENIED", fetched_at=fetched_at,
            )
            return outcome, None

        current_url = url
        for hop in range(self._max_redirects + 1):
            try:
                response = self._transport.get(
                    current_url,
                    timeout=self._timeout,
                    max_bytes=self._max_bytes,
                    user_agent=self._user_agent,
                )
            except Exception as exc:  # noqa: BLE001 - normalize any transport failure
                outcome = FetchOutcome(
                    url=url, outcome="error", http_status=None,
                    error_code=type(exc).__name__, fetched_at=fetched_at,
                )
                return outcome, None

            if response.redirect_to is not None:
                if hop >= self._max_redirects:
                    outcome = FetchOutcome(
                        url=url, outcome="blocked", http_status=response.status_code,
                        error_code="TOO_MANY_REDIRECTS", fetched_at=fetched_at,
                    )
                    return outcome, None
                try:
                    check_url_is_safe(response.redirect_to)
                except UnsafeURLError as exc:
                    outcome = FetchOutcome(
                        url=url, outcome="unsafe", http_status=response.status_code,
                        error_code=str(exc), fetched_at=fetched_at,
                    )
                    return outcome, None
                if not self._policy.is_allowed(response.redirect_to):
                    outcome = FetchOutcome(
                        url=url, outcome="policy_denied", http_status=response.status_code,
                        error_code="ROBOTS_OR_TERMS_POLICY_DENIED", fetched_at=fetched_at,
                    )
                    return outcome, None
                current_url = response.redirect_to
                continue

            content_type = (response.content_type or "").split(";")[0].strip().lower()
            if content_type not in self._allowed_content_types:
                outcome = FetchOutcome(
                    url=url, outcome="blocked", http_status=response.status_code,
                    error_code="CONTENT_TYPE_NOT_ALLOWED", fetched_at=fetched_at,
                    content_type=content_type or None,
                )
                return outcome, None

            truncated = len(response.body) > self._max_bytes
            body_bytes = response.body[: self._max_bytes]
            body_text = body_bytes.decode("utf-8", errors="replace")

            outcome = FetchOutcome(
                url=url, outcome="fetched", http_status=response.status_code,
                error_code=None, fetched_at=fetched_at,
                content_type=content_type, truncated=truncated,
            )
            self._cache.set(
                url,
                {
                    "outcome": {
                        "url": outcome.url,
                        "outcome": outcome.outcome,
                        "http_status": outcome.http_status,
                        "error_code": outcome.error_code,
                        "fetched_at": outcome.fetched_at,
                        "content_type": outcome.content_type,
                        "truncated": outcome.truncated,
                    },
                    "body": body_text,
                },
            )
            return outcome, body_text

        outcome = FetchOutcome(
            url=url, outcome="blocked", http_status=None,
            error_code="TOO_MANY_REDIRECTS", fetched_at=fetched_at,
        )
        return outcome, None
