"""Approved human-facing report language pack.

Loads and validates ``business/report-language-approved.json``: the single
approved runtime language source for the report renderer (see
docs/SYSTEM_SPEC.md section 10 and the integration contract in
prompts/claude-integration.md, "Core to report"). There is no draft JSON
pack in this repository -- the renderer refuses to load anything that does
not match this schema.

The renderer substitutes only approved language text and escaped factual
values -- it never calls an LLM to produce report prose, and every string
value is scanned for prohibited claim tokens (see claims.py) when the pack
is loaded, so a prohibited claim anywhere in the approved content fails the
whole pack closed rather than surfacing per-report.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .claims import ProhibitedClaimError, find_prohibited_claims
from .models import CANONICAL_GAP_CODES

REQUIRED_TOP_LEVEL_KEYS = frozenset({"schema_version", "content_version", "status", "report", "gaps", "publication_rules"})

# docs/SYSTEM_SPEC.md section 10 required report sections, plus the chrome
# needed to render them (title/date/version/coverage labels, headings,
# unknown definition, closing, footer).
REQUIRED_REPORT_KEYS = (
    "title",
    "scan_date_label",
    "score_version_label",
    "coverage_label",
    "introduction",
    "scope",
    "observed_heading",
    "gaps_heading",
    "unknowns_heading",
    "unknown_definition",
    "evidence_heading",
    "closing",
    "footer",
)

# Every gap block must carry a verified observed fact (supplied by the
# snapshot, not the language pack), a "why it matters" mechanism, a bounded
# "what a fix could affect" category list, and an explicit limit statement.
REQUIRED_GAP_FIELDS = ("why_it_matters", "what_a_fix_could_affect", "limit", "next_step")

REQUIRED_PUBLICATION_RULE_KEYS = frozenset(
    {
        "maximum_gap_blocks",
        "minimum_gap_blocks",
        "minimum_evidence_coverage",
        "require_verified_owned_website_status",
        "require_evidence_reference_per_gap",
        "unknown_is_not_absent",
    }
)


class LanguagePackError(ValueError):
    pass


@dataclass(frozen=True)
class GapLanguage:
    why_it_matters: str
    what_a_fix_could_affect: str
    limit: str
    next_step: str


@dataclass(frozen=True)
class LanguagePack:
    schema_version: str
    content_version: str
    status: str
    report: dict[str, str]
    gaps: dict[str, GapLanguage]
    publication_rules: dict[str, object]
    source_path: str | None = None

    def report_text(self, key: str) -> str:
        try:
            return self.report[key]
        except KeyError as exc:
            raise LanguagePackError(f"unknown report language key: {key!r}") from exc

    def render_report_text(self, key: str, **values: object) -> str:
        template = self.report_text(key)
        try:
            return template.format(**values)
        except (KeyError, IndexError) as exc:
            raise LanguagePackError(f"report language key {key!r} placeholder mismatch: {exc}") from exc

    def has_gap(self, code: str) -> bool:
        return code in self.gaps

    def gap(self, code: str) -> GapLanguage:
        try:
            return self.gaps[code]
        except KeyError as exc:
            raise LanguagePackError(f"unknown gap language code: {code!r}") from exc


def _require_nonempty_str(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LanguagePackError(f"{where} must be a non-empty string")
    return value


def _scan_for_prohibited_claims(text: str, source: str) -> None:
    violations = find_prohibited_claims(text)
    if violations:
        raise ProhibitedClaimError(violations, source=source)


def _validate_pack_dict(data: dict, source: str) -> None:
    if not isinstance(data, dict):
        raise LanguagePackError(f"{source}: language pack must be a JSON object")

    missing_top = REQUIRED_TOP_LEVEL_KEYS - data.keys()
    if missing_top:
        raise LanguagePackError(f"{source}: missing top-level keys {sorted(missing_top)}")

    report = data["report"]
    if not isinstance(report, dict):
        raise LanguagePackError(f"{source}: 'report' must be an object")
    missing_report = [k for k in REQUIRED_REPORT_KEYS if k not in report]
    if missing_report:
        raise LanguagePackError(f"{source}: report block missing required keys {missing_report}")
    for key in REQUIRED_REPORT_KEYS:
        value = _require_nonempty_str(report[key], f"{source}: report.{key}")
        _scan_for_prohibited_claims(value, source=f"{source} report.{key}")

    gaps = data["gaps"]
    if not isinstance(gaps, dict):
        raise LanguagePackError(f"{source}: 'gaps' must be an object keyed by canonical gap code")
    missing_gap_codes = CANONICAL_GAP_CODES - gaps.keys()
    if missing_gap_codes:
        raise LanguagePackError(f"{source}: gaps block missing canonical codes {sorted(missing_gap_codes)}")
    unknown_gap_codes = gaps.keys() - CANONICAL_GAP_CODES
    if unknown_gap_codes:
        raise LanguagePackError(f"{source}: gaps block has non-canonical codes {sorted(unknown_gap_codes)}")
    for code, entry in gaps.items():
        if not isinstance(entry, dict):
            raise LanguagePackError(f"{source}: gaps.{code} must be an object")
        missing_fields = [f for f in REQUIRED_GAP_FIELDS if f not in entry]
        if missing_fields:
            raise LanguagePackError(f"{source}: gaps.{code} missing required fields {missing_fields}")
        for field_name in REQUIRED_GAP_FIELDS:
            value = _require_nonempty_str(entry[field_name], f"{source}: gaps.{code}.{field_name}")
            _scan_for_prohibited_claims(value, source=f"{source} gaps.{code}.{field_name}")

    publication_rules = data["publication_rules"]
    if not isinstance(publication_rules, dict):
        raise LanguagePackError(f"{source}: 'publication_rules' must be an object")
    missing_rules = REQUIRED_PUBLICATION_RULE_KEYS - publication_rules.keys()
    if missing_rules:
        raise LanguagePackError(f"{source}: publication_rules missing keys {sorted(missing_rules)}")


def _build_pack(data: dict, source: str | None) -> LanguagePack:
    gaps = {
        code: GapLanguage(
            why_it_matters=entry["why_it_matters"],
            what_a_fix_could_affect=entry["what_a_fix_could_affect"],
            limit=entry["limit"],
            next_step=entry["next_step"],
        )
        for code, entry in data["gaps"].items()
    }
    return LanguagePack(
        schema_version=data["schema_version"],
        content_version=data["content_version"],
        status=data["status"],
        report=dict(data["report"]),
        gaps=gaps,
        publication_rules=dict(data["publication_rules"]),
        source_path=source,
    )


def load_language_pack(path: str | Path) -> LanguagePack:
    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise LanguagePackError(f"could not read language pack at {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LanguagePackError(f"{path}: invalid JSON: {exc}") from exc
    _validate_pack_dict(data, source=str(path))
    return _build_pack(data, source=str(path))


def language_pack_from_dict(data: dict, source: str = "<dict>") -> LanguagePack:
    _validate_pack_dict(data, source=source)
    return _build_pack(data, source=None)
