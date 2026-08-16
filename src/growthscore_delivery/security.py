"""Shared safety primitives: id/URL validation and output escaping.

Every untrusted string from a client configuration passes through these
helpers before it reaches generated HTML, JSON-LD, or a filesystem path.
Nothing here performs a network call.
"""

from __future__ import annotations

import html
import json
import re
from urllib.parse import urlsplit

# IDs are used to build output filenames (products/<id>/index.html) and as
# DOM/data attributes, so they must never contain path separators, dots, or
# markup-significant characters.
SAFE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

# Conservative markup detector: refuses anything that looks like a tag open
# or close, an HTML entity that could smuggle markup, or a script-ish
# protocol. Configuration text is plain copy, not a templating language.
_MARKUP_RE = re.compile(r"<\s*/?\s*[a-zA-Z!]|javascript:|data:text/html", re.IGNORECASE)

# Root domains this module treats as "approved marketplace" purchase
# destinations by default. A client's own canonical site host is always
# allowed in addition to this list. Kept intentionally short: adding a
# marketplace is a deliberate, reviewed change, not an incidental one.
DEFAULT_APPROVED_MARKETPLACE_ROOTS = frozenset(
    {
        "etsy.com",
        "whatnot.com",
        "ebay.com",
        "instagram.com",
        "tiktok.com",
    }
)

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{3}([0-9A-Fa-f]{3}([0-9A-Fa-f]{2})?)?$")
_FONT_STACK_RE = re.compile(r"^[A-Za-z0-9 ,'\"\-]{1,120}$")


class ConfigSecurityError(ValueError):
    """A configuration value failed a safety check."""


def is_safe_id(value: object) -> bool:
    return isinstance(value, str) and bool(SAFE_ID_RE.match(value))


def contains_markup(value: str) -> bool:
    return bool(_MARKUP_RE.search(value))


def require_plain_text(value: object, field_name: str) -> str:
    """Require a non-empty string with no markup, tags, or script protocols."""
    if not isinstance(value, str):
        raise ConfigSecurityError(f"{field_name} must be a string, got {type(value).__name__}")
    if not value.strip():
        raise ConfigSecurityError(f"{field_name} must not be empty")
    if contains_markup(value):
        raise ConfigSecurityError(f"{field_name} contains raw HTML/markup, which is not permitted: {value!r}")
    return value


def require_optional_plain_text(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    return require_plain_text(value, field_name)


def require_https_url(value: object, field_name: str) -> str:
    """Require a well-formed https:// URL with no userinfo or fragment tricks."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigSecurityError(f"{field_name} must be a non-empty https URL string")
    if any(ch in value for ch in ("\r", "\n", "\t", " ")):
        raise ConfigSecurityError(f"{field_name} must not contain control or whitespace characters: {value!r}")
    parts = urlsplit(value)
    if parts.scheme != "https":
        raise ConfigSecurityError(f"{field_name} must use https, got scheme {parts.scheme!r} in {value!r}")
    if not parts.netloc or "@" in parts.netloc:
        raise ConfigSecurityError(f"{field_name} must have a plain host with no embedded credentials: {value!r}")
    if ".." in parts.path:
        raise ConfigSecurityError(f"{field_name} must not contain path traversal segments: {value!r}")
    return value


def require_contact_url(value: object, field_name: str) -> str:
    """Require https:// or mailto: — the only two safe contact link schemes."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigSecurityError(f"{field_name} must be a non-empty URL string")
    if value.startswith("mailto:"):
        address = value[len("mailto:") :]
        if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", address):
            raise ConfigSecurityError(f"{field_name} mailto address is not well-formed: {value!r}")
        return value
    return require_https_url(value, field_name)


def host_of(url: str) -> str:
    return urlsplit(url).hostname or ""


def host_is_approved(host: str, canonical_host: str, approved_roots: frozenset[str]) -> bool:
    host = host.lower()
    if host == canonical_host.lower():
        return True
    for root in approved_roots:
        root = root.lower()
        if host == root or host.endswith("." + root):
            return True
    return False


def require_safe_hex_color(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not _HEX_COLOR_RE.match(value):
        raise ConfigSecurityError(f"{field_name} must be a #rgb/#rrggbb/#rrggbbaa hex color, got {value!r}")
    return value


def require_safe_font_stack(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not _FONT_STACK_RE.match(value):
        raise ConfigSecurityError(
            f"{field_name} must be a plain font-family list (letters, digits, spaces, commas, quotes, hyphens), got {value!r}"
        )
    return value


def escape_html(value: str) -> str:
    """Escape text for use in HTML body/attribute content."""
    return html.escape(value, quote=True)


def escape_json_ld(payload: dict) -> str:
    """Serialize a JSON-LD payload for embedding inside a <script> tag.

    Escapes '</' so the payload cannot prematurely close the surrounding
    script element, and forbids non-ASCII smuggling by keeping ensure_ascii.
    """
    text = json.dumps(payload, ensure_ascii=True, sort_keys=True, indent=2)
    return text.replace("</", "<\\/")
