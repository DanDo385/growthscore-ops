"""URL safety checks shared by the reverse-footprint fetcher.

Blocks non-HTTP(S) schemes, credential-bearing URLs, localhost, link-local,
and private/reserved IP ranges. This guard operates on the URL text and any
literal IP address it contains; it does not perform DNS resolution (that
would be a network call, which the default no-network test suite must not
make). A real network transport must additionally re-validate each resolved
IP address before connecting to defend against DNS rebinding; see
``footprint.fetcher.UrllibTransport`` for where that belongs.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

_ALLOWED_SCHEMES = {"http", "https"}
_BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost")
_BLOCKED_HOSTS = {"localhost"}


class UnsafeURLError(ValueError):
    """Raised when a URL fails the safety guard."""


def _is_disallowed_ip(host: str) -> bool:
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


def check_url_is_safe(url: str) -> None:
    """Raise UnsafeURLError if the URL is not safe to fetch. Returns None
    (does not return a boolean) so call sites cannot accidentally ignore a
    failure by forgetting to check a return value.
    """

    parts = urlsplit(url)

    if parts.scheme.lower() not in _ALLOWED_SCHEMES:
        raise UnsafeURLError(f"unsupported scheme: {parts.scheme!r}")

    if parts.username or parts.password:
        raise UnsafeURLError("credential-bearing URLs are not allowed")

    host = parts.hostname
    if not host:
        raise UnsafeURLError("URL has no hostname")

    host_lower = host.lower()
    if host_lower in _BLOCKED_HOSTS:
        raise UnsafeURLError(f"blocked hostname: {host_lower}")
    if any(host_lower.endswith(suffix) for suffix in _BLOCKED_HOST_SUFFIXES):
        raise UnsafeURLError(f"blocked hostname suffix: {host_lower}")

    # Bracketed IPv6 literals come through urlsplit without brackets already.
    if _is_disallowed_ip(host_lower):
        raise UnsafeURLError(f"blocked IP literal: {host_lower}")


def is_url_safe(url: str) -> bool:
    try:
        check_url_is_safe(url)
    except UnsafeURLError:
        return False
    return True
