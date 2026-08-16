"""`growthscore-ops queue list`: ranked outreach queue."""

import typer

from growthscore_ops.cli.context import cli_session
from growthscore_ops.domain.enums import Lane
from growthscore_ops.services.queue_service import ranked_queue

app = typer.Typer(help="Inspect the ranked outreach queue.")


@app.command("list")
def list_cmd(
    lane: Lane | None = typer.Option(None, "--lane"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    with cli_session() as session:
        rows = ranked_queue(session, lane=lane, limit=limit)
        for row in rows:
            gaps = ",".join(row.top_gaps) or "-"
            blockers = ",".join(row.blocker_codes) or "-"
            typer.echo(
                f"{row.prospect_id}  {row.lane.value:<12} score={row.growth_score} "
                f"coverage={row.evidence_coverage} priority={row.outreach_priority} "
                f"gaps=[{gaps}] blockers=[{blockers}]  {row.handle_or_shop_url}"
            )
