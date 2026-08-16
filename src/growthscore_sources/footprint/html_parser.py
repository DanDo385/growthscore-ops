"""Stdlib-only HTML parsing: title/meta/canonical, JSON-LD blocks, forms, and
visible text, used by the product-copy heuristic, JSON-LD validator, and
email-capture detector. No third-party HTML parsing dependency is required.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from html.parser import HTMLParser

from ..contracts import VerificationStatus
from .models import JsonLdProductResult, ProductCopyHeuristicResult

_SKIP_TEXT_TAGS = {"script", "style", "noscript"}

_PLACEHOLDER_PHRASES = (
    "lorem ipsum",
    "coming soon",
    "description coming soon",
    "product description here",
    "no description available",
    "todo",
    "placeholder",
    "sample product",
    "sample description",
    "insert description",
)


@dataclass
class FormInfo:
    action: str | None
    method: str
    input_types: list = field(default_factory=list)  # list[str]
    text_near_form: str = ""


@dataclass
class ParsedPage:
    title: str | None = None
    meta_description: str | None = None
    canonical_url: str | None = None
    ld_json_blocks: list = field(default_factory=list)  # list[str]
    text_content: str = ""
    forms: list = field(default_factory=list)  # list[FormInfo]


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title: str | None = None
        self.meta_description: str | None = None
        self.canonical_url: str | None = None
        self.ld_json_blocks: list[str] = []
        self._text_parts: list[str] = []
        self.forms: list[FormInfo] = []

        self._in_title = False
        self._in_skip = 0
        self._in_ld_json = False
        self._current_form: FormInfo | None = None

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        tag = tag.lower()

        if tag in _SKIP_TEXT_TAGS:
            if tag == "script" and (attrs_dict.get("type") or "").lower() == "application/ld+json":
                self._in_ld_json = True
            else:
                self._in_skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (attrs_dict.get("name") or "").lower()
            if name == "description" and self.meta_description is None:
                self.meta_description = attrs_dict.get("content")
        elif tag == "link":
            rel = (attrs_dict.get("rel") or "").lower()
            if rel == "canonical" and self.canonical_url is None:
                self.canonical_url = attrs_dict.get("href")
        elif tag == "form":
            self._current_form = FormInfo(
                action=attrs_dict.get("action"),
                method=(attrs_dict.get("method") or "get").lower(),
            )
        elif tag == "input" and self._current_form is not None:
            self._current_form.input_types.append(
                {
                    "type": (attrs_dict.get("type") or "text").lower(),
                    "name": (attrs_dict.get("name") or attrs_dict.get("id") or "").lower(),
                }
            )

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP_TEXT_TAGS:
            if tag == "script" and self._in_ld_json:
                self._in_ld_json = False
            elif self._in_skip > 0:
                self._in_skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag == "form" and self._current_form is not None:
            self.forms.append(self._current_form)
            self._current_form = None

    def handle_data(self, data):
        if self._in_ld_json:
            self.ld_json_blocks.append(data)
            return
        if self._in_title:
            self.title = (self.title or "") + data
            return
        if self._in_skip:
            return
        stripped = data.strip()
        if stripped:
            self._text_parts.append(stripped)
            if self._current_form is not None:
                self._current_form.text_near_form += " " + stripped

    @property
    def text_content(self) -> str:
        return " ".join(self._text_parts)


def parse_html(html_text: str) -> ParsedPage:
    parser = _PageParser()
    parser.feed(html_text)
    title = parser.title.strip() if parser.title else None
    return ParsedPage(
        title=title or None,
        meta_description=parser.meta_description,
        canonical_url=parser.canonical_url,
        ld_json_blocks=parser.ld_json_blocks,
        text_content=parser.text_content,
        forms=parser.forms,
    )


def product_copy_heuristic(url: str, parsed: ParsedPage) -> ProductCopyHeuristicResult:
    """Heuristic only: reports observable copy characteristics with exact
    reasons. Never claims search demand, rankings, indexation, or traffic.
    """

    text = parsed.text_content.strip()
    lowered = text.lower()
    reasons: list[str] = []

    if not text:
        return ProductCopyHeuristicResult(
            url=url, status=VerificationStatus.VERIFIED_FALSE,
            has_descriptive_copy=False,
            reasons=("no visible product/service copy text found on the sampled page",),
        )

    for phrase in _PLACEHOLDER_PHRASES:
        if phrase in lowered:
            reasons.append(f"copy contains placeholder text matching '{phrase}'")
            return ProductCopyHeuristicResult(
                url=url, status=VerificationStatus.VERIFIED_FALSE,
                has_descriptive_copy=False, reasons=tuple(reasons),
            )

    word_count = len(text.split())
    if word_count < 8:
        reasons.append(f"copy is short ({word_count} words), below the 8-word descriptive threshold")
        return ProductCopyHeuristicResult(
            url=url, status=VerificationStatus.VERIFIED_FALSE,
            has_descriptive_copy=False, reasons=tuple(reasons),
        )

    reasons.append(f"copy contains {word_count} words with no matched placeholder phrase")
    return ProductCopyHeuristicResult(
        url=url, status=VerificationStatus.VERIFIED_TRUE,
        has_descriptive_copy=True, reasons=tuple(reasons),
    )


def _iter_json_ld_nodes(block: str):
    try:
        payload = json.loads(block)
    except (json.JSONDecodeError, TypeError):
        return
    candidates = payload if isinstance(payload, list) else [payload]
    for node in candidates:
        if not isinstance(node, dict):
            continue
        if "@graph" in node and isinstance(node["@graph"], list):
            for sub in node["@graph"]:
                if isinstance(sub, dict):
                    yield sub
        else:
            yield node


def validate_product_json_ld(url: str, parsed: ParsedPage) -> list[JsonLdProductResult]:
    results: list[JsonLdProductResult] = []
    saw_malformed = False

    product_nodes = []
    for block in parsed.ld_json_blocks:
        try:
            json.loads(block)
        except (json.JSONDecodeError, TypeError):
            saw_malformed = True
            continue
        for node in _iter_json_ld_nodes(block):
            node_type = node.get("@type")
            types = node_type if isinstance(node_type, list) else [node_type]
            if "Product" in types:
                product_nodes.append(node)

    if not product_nodes:
        reasons = ["no Product structured data (application/ld+json, @type=Product) found on page"]
        if saw_malformed:
            reasons.append("at least one ld+json block on the page was not valid JSON")
        results.append(
            JsonLdProductResult(url=url, found=False, valid=None, key_fields={}, reasons=tuple(reasons))
        )
        return results

    for node in product_nodes:
        reasons = []
        key_fields = {
            "name": node.get("name"),
            "description": node.get("description"),
            "sku": node.get("sku"),
        }
        offers = node.get("offers")
        if isinstance(offers, list):
            offers = offers[0] if offers else None
        price = offers.get("price") if isinstance(offers, dict) else None
        price_currency = offers.get("priceCurrency") if isinstance(offers, dict) else None
        key_fields["price"] = price
        key_fields["priceCurrency"] = price_currency

        valid = True
        if not node.get("name"):
            valid = False
            reasons.append("missing required field: name")
        if offers is None:
            valid = False
            reasons.append("missing required field: offers")
        else:
            if price is None:
                valid = False
                reasons.append("offers is missing required field: price")
            if price_currency is None:
                valid = False
                reasons.append("offers is missing required field: priceCurrency")

        if valid:
            reasons.append("name and offers.price/priceCurrency are all present")

        results.append(
            JsonLdProductResult(url=url, found=True, valid=valid, key_fields=key_fields, reasons=tuple(reasons))
        )

    return results
