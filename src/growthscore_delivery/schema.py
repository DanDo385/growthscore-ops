"""Configuration schema and validation for the storefront/FAQ module.

Implements the "Required inputs" contract from
prompts/claude-delivery-modules.md. Validation is fail-closed: any problem
appends a message to a collected error list, and ``validate_config`` raises
before the builder ever writes a file. Nothing here performs network I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .security import (
    DEFAULT_APPROVED_MARKETPLACE_ROOTS,
    ConfigSecurityError,
    host_is_approved,
    host_of,
    is_safe_id,
    require_contact_url,
    require_https_url,
    require_optional_plain_text,
    require_plain_text,
    require_safe_font_stack,
    require_safe_hex_color,
)

SUPPORTED_SCHEMA_VERSIONS = frozenset({"1.0"})

_CONTACT_PATH_RE = re.compile(r"^/[a-z0-9\-/]*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_THEME_COLOR_KEYS = ("primary_color", "accent_color", "background_color", "text_color")


class ConfigValidationError(ValueError):
    """Raised when a configuration fails validation. Carries all messages found."""

    def __init__(self, errors: list[str]):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


@dataclass
class ValidatedConfig:
    """A configuration that has passed every safety and consistency check."""

    schema_version: str
    site: dict
    platform_links: list
    products: list
    collections: list
    policies: dict | None
    email_capture: dict
    local_presence: dict
    faq: list
    human_handoff: dict
    analytics: dict
    raw: dict = field(repr=False)


class _Collector:
    def __init__(self):
        self.errors: list[str] = []

    def run(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (ConfigSecurityError, ValueError, TypeError) as exc:
            self.errors.append(str(exc))
            return None

    def add(self, message: str) -> None:
        self.errors.append(message)


def _require_dict(value: object, field_name: str, errors: _Collector) -> dict:
    if not isinstance(value, dict):
        errors.add(f"{field_name} must be an object, got {type(value).__name__}")
        return {}
    return value


def _require_list(value: object, field_name: str, errors: _Collector) -> list:
    if not isinstance(value, list):
        errors.add(f"{field_name} must be an array, got {type(value).__name__}")
        return []
    return value


def _require_bool(value: object, field_name: str, errors: _Collector, default: bool = False) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        errors.add(f"{field_name} must be true or false, got {value!r}")
        return default
    return value


def _validate_site(raw_site: dict, errors: _Collector) -> dict:
    site = {}
    site["name"] = errors.run(require_plain_text, raw_site.get("name"), "site.name")
    site["legal_name"] = errors.run(require_plain_text, raw_site.get("legal_name"), "site.legal_name")
    site["description"] = errors.run(require_plain_text, raw_site.get("description"), "site.description")
    site["canonical_url"] = errors.run(require_https_url, raw_site.get("canonical_url"), "site.canonical_url")

    contact_path = raw_site.get("contact_path")
    if not isinstance(contact_path, str) or not _CONTACT_PATH_RE.match(contact_path):
        errors.add(f"site.contact_path must start with '/' and contain only lowercase letters, digits, '-' and '/', got {contact_path!r}")
        site["contact_path"] = None
    else:
        site["contact_path"] = contact_path

    logo_url = raw_site.get("logo_url")
    site["logo_url"] = errors.run(require_https_url, logo_url, "site.logo_url") if logo_url is not None else None

    image_url = raw_site.get("image_url")
    site["image_url"] = errors.run(require_https_url, image_url, "site.image_url") if image_url is not None else None

    raw_theme = raw_site.get("theme") or {}
    theme = {}
    if not isinstance(raw_theme, dict):
        errors.add(f"site.theme must be an object, got {type(raw_theme).__name__}")
    else:
        for key, value in raw_theme.items():
            if key in _THEME_COLOR_KEYS:
                theme[key] = errors.run(require_safe_hex_color, value, f"site.theme.{key}")
            elif key == "font_family":
                theme[key] = errors.run(require_safe_font_stack, value, "site.theme.font_family")
            else:
                errors.add(f"site.theme has unsupported key {key!r}")
    site["theme"] = {k: v for k, v in theme.items() if v is not None}
    return site


def _validate_platform_links(raw_links: list, errors: _Collector) -> list:
    links = []
    for i, raw in enumerate(raw_links):
        d = _require_dict(raw, f"platform_links[{i}]", errors)
        platform = errors.run(require_plain_text, d.get("platform"), f"platform_links[{i}].platform")
        url = errors.run(require_https_url, d.get("url"), f"platform_links[{i}].url")
        if platform is not None and url is not None:
            links.append({"platform": platform, "url": url})
    return links


def _validate_products(raw_products: list, canonical_host: str, errors: _Collector) -> list:
    products = []
    seen_ids: set[str] = set()
    for i, raw in enumerate(raw_products):
        d = _require_dict(raw, f"products[{i}]", errors)
        pid = d.get("id")
        if not is_safe_id(pid):
            errors.add(f"products[{i}].id must match ^[a-z0-9][a-z0-9-]{{0,63}}$, got {pid!r}")
            continue
        if pid in seen_ids:
            errors.add(f"duplicate product id {pid!r}")
            continue
        name = errors.run(require_plain_text, d.get("name"), f"products[{i}].name")
        description = errors.run(require_plain_text, d.get("description"), f"products[{i}].description")
        image_url = errors.run(require_https_url, d.get("image_url"), f"products[{i}].image_url")
        price_display = errors.run(require_plain_text, d.get("price_display"), f"products[{i}].price_display")
        availability_display = errors.run(
            require_plain_text, d.get("availability_display"), f"products[{i}].availability_display"
        )
        purchase_url = errors.run(require_https_url, d.get("purchase_url"), f"products[{i}].purchase_url")
        if purchase_url is not None:
            host = host_of(purchase_url)
            if not host_is_approved(host, canonical_host, DEFAULT_APPROVED_MARKETPLACE_ROOTS):
                errors.add(
                    f"products[{i}].purchase_url host {host!r} is not the client's own domain or an approved "
                    f"marketplace ({sorted(DEFAULT_APPROVED_MARKETPLACE_ROOTS)})"
                )
                purchase_url = None

        raw_attrs = d.get("attributes")
        attributes = {}
        if raw_attrs is not None:
            if not isinstance(raw_attrs, dict):
                errors.add(f"products[{i}].attributes must be an object, got {type(raw_attrs).__name__}")
            else:
                for key, value in raw_attrs.items():
                    safe_key = errors.run(require_plain_text, key, f"products[{i}].attributes key")
                    safe_value = errors.run(require_plain_text, value, f"products[{i}].attributes[{key}]")
                    if safe_key is not None and safe_value is not None:
                        attributes[safe_key] = safe_value

        if None in (name, description, image_url, price_display, availability_display, purchase_url):
            continue
        seen_ids.add(pid)
        products.append(
            {
                "id": pid,
                "name": name,
                "description": description,
                "image_url": image_url,
                "price_display": price_display,
                "availability_display": availability_display,
                "purchase_url": purchase_url,
                "attributes": attributes,
            }
        )
    return products


def _validate_collections(raw_collections: list, product_ids: set[str], errors: _Collector) -> list:
    collections = []
    seen_ids: set[str] = set()
    for i, raw in enumerate(raw_collections):
        d = _require_dict(raw, f"collections[{i}]", errors)
        cid = d.get("id")
        if not is_safe_id(cid):
            errors.add(f"collections[{i}].id must match ^[a-z0-9][a-z0-9-]{{0,63}}$, got {cid!r}")
            continue
        if cid in seen_ids:
            errors.add(f"duplicate collection id {cid!r}")
            continue
        name = errors.run(require_plain_text, d.get("name"), f"collections[{i}].name")
        raw_pids = _require_list(d.get("product_ids"), f"collections[{i}].product_ids", errors)
        pids = []
        for pid in raw_pids:
            if pid not in product_ids:
                errors.add(f"collections[{i}].product_ids references unknown product id {pid!r}")
                continue
            pids.append(pid)
        if name is None:
            continue
        seen_ids.add(cid)
        collections.append({"id": cid, "name": name, "product_ids": pids})
    return collections


def _validate_policies(raw_policies: object, errors: _Collector) -> dict | None:
    if raw_policies is None:
        return None
    d = _require_dict(raw_policies, "policies", errors)
    policies = {}
    policies["shipping"] = errors.run(require_optional_plain_text, d.get("shipping"), "policies.shipping")
    policies["returns"] = errors.run(require_optional_plain_text, d.get("returns"), "policies.returns")
    privacy_url = d.get("privacy_url")
    policies["privacy_url"] = errors.run(require_https_url, privacy_url, "policies.privacy_url") if privacy_url else None
    terms_url = d.get("terms_url")
    policies["terms_url"] = errors.run(require_https_url, terms_url, "policies.terms_url") if terms_url else None
    if not any(policies.values()):
        return None
    return policies


def _validate_email_capture(raw: object, errors: _Collector) -> dict:
    d = _require_dict(raw or {}, "email_capture", errors)
    enabled = _require_bool(d.get("enabled"), "email_capture.enabled", errors, default=False)
    if not enabled:
        return {"enabled": False}

    endpoint_url = errors.run(require_https_url, d.get("endpoint_url"), "email_capture.endpoint_url")
    consent_text = errors.run(require_plain_text, d.get("consent_text"), "email_capture.consent_text")
    privacy_url = errors.run(require_https_url, d.get("privacy_url"), "email_capture.privacy_url")
    success_text = errors.run(require_plain_text, d.get("success_text"), "email_capture.success_text")
    error_text = errors.run(require_plain_text, d.get("error_text"), "email_capture.error_text")

    if None in (endpoint_url, consent_text, privacy_url, success_text, error_text):
        errors.add(
            "email_capture.enabled is true but endpoint_url, consent_text, privacy_url, success_text, and "
            "error_text are not all supplied; the form must be fully configured or disabled"
        )
        return {"enabled": False}

    return {
        "enabled": True,
        "endpoint_url": endpoint_url,
        "consent_text": consent_text,
        "privacy_url": privacy_url,
        "success_text": success_text,
        "error_text": error_text,
    }


def _validate_local_presence(raw: object, errors: _Collector) -> dict:
    d = _require_dict(raw or {}, "local_presence", errors)
    enabled = _require_bool(d.get("enabled"), "local_presence.enabled", errors, default=False)
    if not enabled:
        return {"enabled": False}

    evidence = errors.run(
        require_plain_text, d.get("verified_evidence_reference"), "local_presence.verified_evidence_reference"
    )
    address = errors.run(require_optional_plain_text, d.get("address"), "local_presence.address")
    service_area = errors.run(require_optional_plain_text, d.get("service_area"), "local_presence.service_area")
    hours = errors.run(require_optional_plain_text, d.get("hours"), "local_presence.hours")

    if evidence is None or (address is None and service_area is None):
        errors.add(
            "local_presence.enabled is true but requires a verified_evidence_reference plus an address or "
            "service_area; unverified local mode is refused"
        )
        return {"enabled": False}

    return {
        "enabled": True,
        "verified_evidence_reference": evidence,
        "address": address,
        "service_area": service_area,
        "hours": hours,
    }


def _validate_faq(raw_faq: list, errors: _Collector) -> list:
    faq = []
    seen_ids: set[str] = set()
    seen_questions: set[str] = set()
    seen_aliases: set[str] = set()
    for i, raw in enumerate(raw_faq):
        d = _require_dict(raw, f"faq[{i}]", errors)
        fid = d.get("id")
        if not is_safe_id(fid):
            errors.add(f"faq[{i}].id must match ^[a-z0-9][a-z0-9-]{{0,63}}$, got {fid!r}")
            continue
        if fid in seen_ids:
            errors.add(f"duplicate faq id {fid!r}")
            continue

        question = errors.run(require_plain_text, d.get("question"), f"faq[{i}].question")
        answer = errors.run(require_plain_text, d.get("answer"), f"faq[{i}].answer")
        source_reference = errors.run(
            require_optional_plain_text, d.get("source_reference"), f"faq[{i}].source_reference"
        )
        review_date = d.get("review_date")
        if review_date is not None and (not isinstance(review_date, str) or not _DATE_RE.match(review_date)):
            errors.add(f"faq[{i}].review_date must be an ISO date string YYYY-MM-DD, got {review_date!r}")
            review_date = None
        escalate = _require_bool(d.get("escalate"), f"faq[{i}].escalate", errors, default=False)

        raw_aliases = _require_list(d.get("aliases", []), f"faq[{i}].aliases", errors)
        aliases = []
        for alias in raw_aliases:
            safe_alias = errors.run(require_plain_text, alias, f"faq[{i}].aliases")
            if safe_alias is None:
                continue
            norm = safe_alias.strip().lower()
            if norm in seen_aliases:
                errors.add(f"faq[{i}] alias {safe_alias!r} duplicates an alias used by another entry")
                continue
            seen_aliases.add(norm)
            aliases.append(safe_alias)

        if question is None or answer is None:
            continue
        norm_question = question.strip().lower()
        if norm_question in seen_questions:
            errors.add(f"faq[{i}].question duplicates another entry's question")
            continue
        seen_questions.add(norm_question)
        seen_ids.add(fid)
        faq.append(
            {
                "id": fid,
                "question": question,
                "aliases": aliases,
                "answer": answer,
                "source_reference": source_reference,
                "review_date": review_date,
                "escalate": escalate,
            }
        )
    return faq


def _validate_human_handoff(raw: object, errors: _Collector) -> dict:
    d = _require_dict(raw, "human_handoff", errors)
    label = errors.run(require_plain_text, d.get("label"), "human_handoff.label")
    url = errors.run(require_contact_url, d.get("url"), "human_handoff.url")
    hours_text = errors.run(require_optional_plain_text, d.get("hours_text"), "human_handoff.hours_text")
    if label is None or url is None:
        return {"label": None, "url": None, "hours_text": hours_text}
    return {"label": label, "url": url, "hours_text": hours_text}


def _validate_analytics(raw: object, errors: _Collector) -> dict:
    d = _require_dict(raw or {}, "analytics", errors)
    enabled = _require_bool(d.get("enabled"), "analytics.enabled", errors, default=False)
    if enabled:
        errors.add(
            "analytics.enabled must be false; this lane ships only inert documented placeholders, no network "
            "analytics integration"
        )
    note = errors.run(require_optional_plain_text, d.get("note"), "analytics.note")
    return {"enabled": False, "note": note}


def validate_config(raw: dict) -> ValidatedConfig:
    """Validate a raw configuration dict. Raises ConfigValidationError on any problem."""
    errors = _Collector()

    if not isinstance(raw, dict):
        raise ConfigValidationError([f"config root must be an object, got {type(raw).__name__}"])

    schema_version = raw.get("schema_version")
    if schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        errors.add(
            f"schema_version {schema_version!r} is not supported; supported versions are "
            f"{sorted(SUPPORTED_SCHEMA_VERSIONS)}"
        )

    raw_site = _require_dict(raw.get("site"), "site", errors)
    site = _validate_site(raw_site, errors)
    canonical_host = host_of(site.get("canonical_url") or "") if site.get("canonical_url") else ""

    platform_links = _validate_platform_links(_require_list(raw.get("platform_links", []), "platform_links", errors), errors)
    products = _validate_products(_require_list(raw.get("products", []), "products", errors), canonical_host, errors)
    product_ids = {p["id"] for p in products}
    collections = _validate_collections(
        _require_list(raw.get("collections", []), "collections", errors), product_ids, errors
    )
    policies = _validate_policies(raw.get("policies"), errors)
    email_capture = _validate_email_capture(raw.get("email_capture"), errors)
    local_presence = _validate_local_presence(raw.get("local_presence"), errors)
    faq = _validate_faq(_require_list(raw.get("faq", []), "faq", errors), errors)
    human_handoff = _validate_human_handoff(raw.get("human_handoff"), errors)
    analytics = _validate_analytics(raw.get("analytics"), errors)

    if errors.errors:
        raise ConfigValidationError(errors.errors)

    return ValidatedConfig(
        schema_version=schema_version,
        site=site,
        platform_links=platform_links,
        products=products,
        collections=collections,
        policies=policies,
        email_capture=email_capture,
        local_presence=local_presence,
        faq=faq,
        human_handoff=human_handoff,
        analytics=analytics,
        raw=raw,
    )
