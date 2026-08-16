"""`growthscore-ops prospects ...` and `evidence ...`: import and inspection."""

import json
from pathlib import Path

import typer

from growthscore_ops.cli.context import cli_session
from growthscore_ops.domain.schemas import EvidenceCreate, MomentumObservationCreate, ProspectCreate
from growthscore_ops.services.prospects import (
    add_evidence,
    add_momentum_observation,
    create_prospect,
    get_prospect,
    list_evidence_for_prospect,
    list_momentum_observations,
    list_prospects,
)

app = typer.Typer(help="Import and inspect prospects.")
evidence_app = typer.Typer(help="Inspect evidence for a prospect.")


@app.command("import-fixture")
def import_fixture(path: Path = typer.Argument(..., exists=True, readable=True)) -> None:
    """Load prospects + evidence + momentum observations from a JSON fixture.

    Fixture shape: {"prospects": [{..ProspectCreate fields.., "evidence": [..],
    "momentum_observations": [..]}]}. No network calls; import or manual
    fixture data only.
    """
    payload = json.loads(path.read_text())
    created_ids: list[str] = []
    with cli_session() as session:
        for entry in payload.get("prospects", []):
            prospect_data = ProspectCreate(
                source_platform=entry["source_platform"],
                handle_or_shop_url=entry["handle_or_shop_url"],
                display_name=entry.get("display_name"),
                source_external_id=entry.get("source_external_id"),
            )
            prospect = create_prospect(session, prospect_data)
            created_ids.append(prospect.id)

            for ev in entry.get("evidence", []):
                add_evidence(session, EvidenceCreate(prospect_id=prospect.id, **ev))

            for mo in entry.get("momentum_observations", []):
                add_momentum_observation(
                    session, MomentumObservationCreate(prospect_id=prospect.id, **mo)
                )

    for pid in created_ids:
        typer.echo(pid)
    typer.echo(f"Imported {len(created_ids)} prospect(s) from {path}", err=True)


@app.command("list")
def list_cmd(limit: int = typer.Option(50, "--limit")) -> None:
    with cli_session() as session:
        for prospect in list_prospects(session, limit=limit):
            typer.echo(
                f"{prospect.id}  {prospect.source_platform.value:<10} {prospect.status.value:<12} "
                f"{prospect.lane.value:<12} score={prospect.growth_score} "
                f"coverage={prospect.evidence_coverage} {prospect.handle_or_shop_url}"
            )


@app.command("show")
def show(prospect_id: str) -> None:
    with cli_session() as session:
        prospect = get_prospect(session, prospect_id)
        if prospect is None:
            typer.echo(f"No prospect {prospect_id}", err=True)
            raise typer.Exit(code=1)
        typer.echo(json.dumps(_prospect_to_dict(prospect), indent=2, default=str))


def _prospect_to_dict(prospect) -> dict:
    return {
        "id": prospect.id,
        "source_platform": prospect.source_platform.value,
        "handle_or_shop_url": prospect.handle_or_shop_url,
        "display_name": prospect.display_name,
        "status": prospect.status.value,
        "lane": prospect.lane.value,
        "owned_website_status": prospect.owned_website_status.value,
        "owned_website_url": prospect.owned_website_url,
        "seo_basics_status": prospect.seo_basics_status.value,
        "email_capture_status": prospect.email_capture_status.value,
        "gbp_relevant_status": prospect.gbp_relevant_status.value,
        "gbp_status": prospect.gbp_status.value,
        "responsiveness_status": prospect.responsiveness_status.value,
        "response_time_minutes": prospect.response_time_minutes,
        "growth_score": prospect.growth_score,
        "growth_score_version": prospect.growth_score_version,
        "evidence_coverage": prospect.evidence_coverage,
        "top_gaps": prospect.top_gaps,
        "outreach_priority": prospect.outreach_priority,
        "priority_version": prospect.priority_version,
        "last_scanned_at": prospect.last_scanned_at,
    }


@evidence_app.command("list")
def evidence_list(prospect_id: str) -> None:
    with cli_session() as session:
        for e in list_evidence_for_prospect(session, prospect_id):
            typer.echo(
                f"{e.id}  {e.field_name:<24} {e.verification_status.value:<16} "
                f"observed_at={e.observed_at.isoformat()} value={json.dumps(e.observed_value)}"
            )


@evidence_app.command("momentum")
def momentum_list(prospect_id: str) -> None:
    with cli_session() as session:
        for m in list_momentum_observations(session, prospect_id):
            typer.echo(
                f"{m.id}  {m.platform.value:<10} {m.signal_type.value:<18} "
                f"value={m.value} unit={m.unit} velocity={m.is_velocity} "
                f"status={m.verification_status.value} observed_at={m.observed_at.isoformat()}"
            )
