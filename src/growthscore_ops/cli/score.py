"""`growthscore-ops score run <prospect_id>`."""

import typer

from growthscore_ops.cli.context import cli_session, cli_settings
from growthscore_ops.services.prospects import get_prospect
from growthscore_ops.services.scan_service import run_scan

app = typer.Typer(help="Score one prospect from stored evidence.")


@app.command("run")
def run(prospect_id: str) -> None:
    with cli_session() as session:
        prospect = get_prospect(session, prospect_id)
        if prospect is None:
            typer.echo(f"No prospect {prospect_id}", err=True)
            raise typer.Exit(code=1)
        _, result = run_scan(session, prospect, settings=cli_settings())
        typer.echo(result.model_dump_json(indent=2))
