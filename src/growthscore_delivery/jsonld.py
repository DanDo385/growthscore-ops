"""JSON-LD builders. Every field traces to a configured value — nothing is
inferred, guessed, or defaulted from example data.
"""

from __future__ import annotations

import re

# Only mapped when the display string is an unambiguous, safe match. Any
# other phrasing (e.g. "usually ships in 2 weeks", "made to order") is left
# out of structured data rather than guessed at.
_AVAILABILITY_MAP = {
    "in stock": "https://schema.org/InStock",
    "out of stock": "https://schema.org/OutOfStock",
    "sold out": "https://schema.org/OutOfStock",
    "preorder": "https://schema.org/PreOrder",
    "pre-order": "https://schema.org/PreOrder",
}

# Only a plain "$NN.NN" or "$NN" USD display string is parsed into a
# machine price. Anything else (a range, "or best offer", a non-USD symbol)
# is left out of structured data rather than approximated.
_USD_PRICE_RE = re.compile(r"^\$(\d+(?:\.\d{2})?)$")


def organization_json_ld(site: dict, platform_links: list) -> dict:
    payload = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site["legal_name"],
        "url": site["canonical_url"],
        "description": site["description"],
    }
    if site.get("logo_url"):
        payload["logo"] = site["logo_url"]
    same_as = [link["url"] for link in platform_links]
    if same_as:
        payload["sameAs"] = same_as
    return payload


def local_business_json_ld(site: dict, platform_links: list, local_presence: dict) -> dict:
    payload = organization_json_ld(site, platform_links)
    payload["@type"] = "LocalBusiness"
    if local_presence.get("address"):
        payload["address"] = local_presence["address"]
    if local_presence.get("service_area"):
        payload["areaServed"] = local_presence["service_area"]
    if local_presence.get("hours"):
        payload["openingHours"] = local_presence["hours"]
    return payload


def product_json_ld(product: dict, site: dict) -> dict:
    offer: dict = {
        "@type": "Offer",
        "url": product["purchase_url"],
    }

    price_match = _USD_PRICE_RE.match(product["price_display"].strip())
    if price_match:
        offer["price"] = price_match.group(1)
        offer["priceCurrency"] = "USD"

    availability = _AVAILABILITY_MAP.get(product["availability_display"].strip().lower())
    if availability:
        offer["availability"] = availability

    payload = {
        "@context": "https://schema.org",
        "@type": "Product",
        "sku": product["id"],
        "name": product["name"],
        "description": product["description"],
        "image": product["image_url"],
        "offers": offer,
        "brand": {"@type": "Brand", "name": site["legal_name"]},
    }
    return payload
