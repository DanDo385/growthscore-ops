"""One-page Growth Score report renderer.

Implements the report renderer contract in docs/SYSTEM_SPEC.md section 10
and the refusal conditions in the integration contract
(prompts/claude-integration.md, "Core to report"). No LLM calls, no network
calls: report prose comes only from the approved language pack
(language.py, business/report-language-approved.json) with escaped factual
substitutions. Every gap block renders four required parts: the verified
observed fact, the "why it matters" mechanism, the bounded "what a fix
could affect" categories, and an explicit limit statement.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _esc
from pathlib import Path

from .claims import find_prohibited_claims
from .language import LanguagePack
from .models import GAP_CODE_FIELD_NAMES, ProspectReportSnapshot

VERIFIED_WEBSITE_STATES = frozenset({"verified_true", "verified_false"})


@dataclass(frozen=True)
class GateFailure:
    code: str
    detail: str


class ReportRefused(Exception):
    """Raised instead of writing any prospect-facing file when the
    publication gate fails. No HTML or JSON is written when this is
    raised."""

    def __init__(self, failures: list[GateFailure]):
        self.failures = failures
        detail = "; ".join(f"{f.code}: {f.detail}" for f in failures)
        super().__init__(f"report refused ({len(failures)} gate failure(s)): {detail}")


def evaluate_publication_gate(
    snapshot: ProspectReportSnapshot, language: LanguagePack
) -> list[GateFailure]:
    """Return the list of gate failures. Empty list means publish is allowed."""
    failures: list[GateFailure] = []
    rules = language.publication_rules
    min_coverage = rules.get("minimum_evidence_coverage", 0.70)
    max_gap_blocks = rules.get("maximum_gap_blocks")

    if snapshot.growth_score is None:
        failures.append(GateFailure("SCORE_NULL", "growth_score is null"))

    if not snapshot.publication_eligible:
        failures.append(GateFailure("PUBLICATION_INELIGIBLE", "publication_eligible is false"))

    if rules.get("require_verified_owned_website_status", True) and (
        snapshot.website_status not in VERIFIED_WEBSITE_STATES
    ):
        failures.append(
            GateFailure(
                "WEBSITE_STATUS_UNVERIFIED",
                f"website_status={snapshot.website_status!r} is not a verified state",
            )
        )

    if snapshot.evidence_coverage is None or snapshot.evidence_coverage < min_coverage:
        failures.append(
            GateFailure(
                "EVIDENCE_COVERAGE_BELOW_MINIMUM",
                f"evidence_coverage={snapshot.evidence_coverage!r} is below {min_coverage}",
            )
        )

    if max_gap_blocks is not None and len(snapshot.gaps) > max_gap_blocks:
        failures.append(
            GateFailure(
                "GAP_COUNT_EXCEEDS_MAXIMUM",
                f"{len(snapshot.gaps)} gap blocks exceeds the maximum of {max_gap_blocks}",
            )
        )

    unknown_field_names = {u.field_name for u in snapshot.unknowns}

    for gap in snapshot.gaps:
        if rules.get("require_evidence_reference_per_gap", True) and not gap.evidence:
            failures.append(GateFailure("GAP_WITHOUT_EVIDENCE", f"gap {gap.code!r} has no evidence"))

        if not language.has_gap(gap.code):
            failures.append(
                GateFailure("UNKNOWN_LANGUAGE_KEY", f"gap {gap.code!r} has no approved language entry")
            )

        if rules.get("unknown_is_not_absent", True):
            underlying_field = GAP_CODE_FIELD_NAMES.get(gap.code)
            if underlying_field is not None and underlying_field in unknown_field_names:
                failures.append(
                    GateFailure(
                        "UNKNOWN_PRESENTED_AS_ABSENT",
                        f"gap {gap.code!r} and unknown {underlying_field!r} both reference the same criterion",
                    )
                )

        violations = find_prohibited_claims(gap.observed_fact)
        if violations:
            joined = "; ".join(f"{v.token!r} ({v.reason})" for v in violations)
            failures.append(
                GateFailure(
                    "PROHIBITED_CLAIM_CONTENT",
                    f"gap {gap.code!r} observed_fact contains prohibited claim content: {joined}",
                )
            )

    for unknown in snapshot.unknowns:
        violations = find_prohibited_claims(unknown.note or "")
        if violations:
            joined = "; ".join(f"{v.token!r} ({v.reason})" for v in violations)
            failures.append(
                GateFailure(
                    "PROHIBITED_CLAIM_CONTENT",
                    f"unknown {unknown.field_name!r} note contains prohibited claim content: {joined}",
                )
            )

    return failures


def build_output_basename(snapshot: ProspectReportSnapshot) -> str:
    """Deterministic filename stem from prospect_id and scan_id only.

    prospect_id/scan_id are validated in models.py to be safe filename
    slugs; raw shop/display text is never used in the filename.
    """
    return f"{snapshot.prospect_id}_{snapshot.scan_id}"


def _render_gap_html(gap, language: LanguagePack) -> str:
    gap_language = language.gap(gap.code)

    evidence_html = "".join(
        f'<li><span class="evidence-id">{_esc(e.evidence_id)}</span>'
        + (f' &mdash; <a href="{_esc(e.url)}">{_esc(e.url)}</a>' if e.url else "")
        + "</li>"
        for e in gap.evidence
    )

    return f"""
    <article class="gap">
      <h3 class="gap-code">{_esc(gap.code)}</h3>
      <p class="gap-observed-fact"><strong>Observed:</strong> {_esc(gap.observed_fact)}</p>
      <p class="gap-why-it-matters"><strong>Why it matters:</strong> {_esc(gap_language.why_it_matters)}</p>
      <p class="gap-fix-affects"><strong>What a fix could affect:</strong> {_esc(gap_language.what_a_fix_could_affect)}</p>
      <p class="gap-limit"><strong>Limit:</strong> {_esc(gap_language.limit)}</p>
      <p class="gap-next-step"><strong>Next step:</strong> {_esc(gap_language.next_step)}</p>
      <ul class="gap-evidence">{evidence_html}</ul>
    </article>
    """.strip()


def render_html(snapshot: ProspectReportSnapshot, language: LanguagePack) -> str:
    """Render the single-page report HTML. Caller must have already
    confirmed evaluate_publication_gate(snapshot, language) == []."""

    display_name = snapshot.display_name or snapshot.prospect_id
    title = language.render_report_text(
        "title", display_name=_esc(display_name), growth_score=snapshot.growth_score
    )

    gaps_html = "".join(_render_gap_html(g, language) for g in snapshot.gaps) or (
        '<p class="no-gaps">No verified gaps in the top-gap list for this scan.</p>'
    )

    unknowns_items = "".join(
        f"<li>{_esc(u.field_name)}{': ' + _esc(u.note) if u.note else ''}</li>" for u in snapshot.unknowns
    )
    blocker_items = "".join(
        f"<li>{_esc(b.code)}{': ' + _esc(b.detail) if b.detail else ''}</li>" for b in snapshot.blockers
    )
    unknowns_html = f"<ul>{unknowns_items}{blocker_items}</ul>" if (unknowns_items or blocker_items) else (
        "<p>None recorded for this scan.</p>"
    )

    evidence_appendix_rows = "".join(
        f'<tr><td>{_esc(g.code)}</td><td>{_esc(e.evidence_id)}</td><td>{_esc(e.url or "")}</td></tr>'
        for g in snapshot.gaps
        for e in g.evidence
    )

    coverage_pct = (
        f"{round(snapshot.evidence_coverage * 100)}%" if snapshot.evidence_coverage is not None else "unknown"
    )

    footer_disclaimer = language.report_text("footer")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
    margin: 0; padding: 0; color: #1a1a1a; background: #ffffff;
    max-width: 840px; margin-inline: auto; padding: 24px;
  }}
  header {{ border-bottom: 2px solid #1a1a1a; padding-bottom: 12px; margin-bottom: 16px; }}
  h1 {{ font-size: 1.5rem; margin: 0 0 4px 0; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: 0.85rem; color: #444; }}
  .score-panel {{ display: flex; align-items: baseline; gap: 24px; margin: 16px 0; }}
  .score-value {{ font-size: 2.5rem; font-weight: 700; }}
  section {{ margin: 20px 0; }}
  h2 {{ font-size: 1.05rem; border-bottom: 1px solid #ccc; padding-bottom: 4px; }}
  .gap {{ border: 1px solid #ddd; border-radius: 6px; padding: 12px; margin: 10px 0; }}
  .gap-code {{ font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; color: #555; margin: 0 0 6px 0; }}
  .gap-why-it-matters {{ color: #333; }}
  .gap-limit {{ color: #666; }}
  .gap-next-step {{ font-style: italic; }}
  .gap-evidence {{ font-size: 0.78rem; color: #666; margin: 6px 0 0 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.78rem; }}
  th, td {{ border: 1px solid #ddd; padding: 4px 6px; text-align: left; }}
  footer {{ margin-top: 24px; padding-top: 12px; border-top: 1px solid #ccc; font-size: 0.72rem; color: #666; }}
  @media print {{
    body {{ padding: 0; max-width: none; }}
    @page {{ size: auto; margin: 12mm; }}
  }}
</style>
</head>
<body>
<header>
  <h1>{_esc(title)}</h1>
  <div class="meta">
    <span>{_esc(snapshot.source_platform)}</span>
    <span>{_esc(language.report_text("scan_date_label"))}: {_esc(snapshot.scan_timestamp)}</span>
    <span>{_esc(language.report_text("score_version_label"))}: {_esc(snapshot.score_version)}</span>
  </div>
</header>

<section class="score-panel">
  <div>
    <div class="score-value">{snapshot.growth_score}</div>
    <div>{_esc(language.report_text("introduction"))}</div>
  </div>
  <div>{_esc(language.report_text("coverage_label"))}: {coverage_pct}</div>
</section>

<section>
  <h2>{_esc(language.report_text("observed_heading"))}</h2>
  <p>{_esc(language.report_text("scope"))}</p>
</section>

<section>
  <h2>{_esc(language.report_text("gaps_heading"))}</h2>
  {gaps_html}
</section>

<section>
  <h2>{_esc(language.report_text("unknowns_heading"))}</h2>
  <p>{_esc(language.report_text("unknown_definition"))}</p>
  {unknowns_html}
</section>

<section>
  <p class="next-step">{_esc(language.report_text("closing"))}</p>
</section>

<section>
  <h2>{_esc(language.report_text("evidence_heading"))}</h2>
  <table>
    <thead><tr><th>Gap</th><th>Evidence ID</th><th>Source URL</th></tr></thead>
    <tbody>{evidence_appendix_rows}</tbody>
  </table>
</section>

<footer>{_esc(footer_disclaimer)}</footer>
</body>
</html>
"""


def render_report(
    snapshot: ProspectReportSnapshot,
    language: LanguagePack,
    output_dir: str | Path,
) -> RenderResult:
    """Render and write the HTML + JSON snapshot for one prospect report.

    Raises ReportRefused (writing no files) if the publication gate fails.
    """
    failures = evaluate_publication_gate(snapshot, language)
    if failures:
        raise ReportRefused(failures)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    basename = build_output_basename(snapshot)
    html_path = output_dir / f"{basename}.html"
    json_path = output_dir / f"{basename}.json"

    html = render_html(snapshot, language)
    snapshot_json = json.dumps(snapshot.to_dict(), sort_keys=True, indent=2) + "\n"

    html_path.write_text(html, encoding="utf-8")
    json_path.write_text(snapshot_json, encoding="utf-8")

    return RenderResult(html_path=html_path, json_path=json_path, html=html, snapshot_json=snapshot_json)


@dataclass(frozen=True)
class RenderResult:
    html_path: Path
    json_path: Path
    html: str
    snapshot_json: str
