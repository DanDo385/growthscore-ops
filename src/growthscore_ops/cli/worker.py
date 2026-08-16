"""`growthscore-ops worker ...`: restart-safe, bounded, idempotent jobs."""

import typer

from growthscore_ops.cli.context import cli_session, cli_session_factory, cli_settings
from growthscore_ops.services.jobs import run_bounded_loop, run_tick

app = typer.Typer(help="Run worker ticks. No uncontrolled daemon: bounded and one-shot only.")


@app.command("tick")
def tick() -> None:
    """Run exactly one worker tick: score pending prospects, refresh priorities,
    reconcile follow-up cadence rows. Idempotent and restart-safe."""
    with cli_session() as session:
        summary = run_tick(session, settings=cli_settings())
    typer.echo(
        f"scored={summary.prospects_scored} "
        f"priorities_recomputed={summary.priorities_recomputed} "
        f"followups_reconciled={summary.followups_reconciled}"
    )


@app.command("loop")
def loop(max_ticks: int = typer.Option(10, "--max-ticks", min=1)) -> None:
    """Run up to --max-ticks ticks, stopping early once a tick finds no work."""
    summaries = run_bounded_loop(cli_session_factory(), max_ticks=max_ticks, settings=cli_settings())
    for i, summary in enumerate(summaries, start=1):
        typer.echo(
            f"tick {i}: scored={summary.prospects_scored} "
            f"priorities_recomputed={summary.priorities_recomputed} "
            f"followups_reconciled={summary.followups_reconciled}"
        )
    typer.echo(f"Ran {len(summaries)} tick(s).", err=True)
