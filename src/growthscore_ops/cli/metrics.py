"""`growthscore-ops metrics review`: aggregate review metrics for a period."""

from datetime import UTC, datetime

import typer

from growthscore_ops.cli.context import cli_session
from growthscore_ops.services.metrics import aggregate_review_metrics

app = typer.Typer(help="Aggregate review metrics for a period.")


@app.command("review")
def review(
    start: str = typer.Option(..., help="ISO 8601 period start."),
    end: str = typer.Option(..., help="ISO 8601 period end."),
) -> None:
    period_start = datetime.fromisoformat(start)
    period_end = datetime.fromisoformat(end)
    if period_start.tzinfo is None:
        period_start = period_start.replace(tzinfo=UTC)
    if period_end.tzinfo is None:
        period_end = period_end.replace(tzinfo=UTC)
    with cli_session() as session:
        metrics = aggregate_review_metrics(session, period_start, period_end)
        typer.echo(metrics.model_dump_json(indent=2))
