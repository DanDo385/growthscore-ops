"""GROWTHSCORE-OPS CLI. Local operating kernel: no network calls, no sends."""

import typer

from growthscore_ops.cli import crm, db, metrics, prospects, queue, score, worker

app = typer.Typer(
    help="GROWTHSCORE-OPS: local scoring, storage, CRM, jobs, and analytics kernel.",
    no_args_is_help=True,
)

app.add_typer(db.app, name="db")
app.add_typer(prospects.app, name="prospects")
app.add_typer(prospects.evidence_app, name="evidence")
app.add_typer(score.app, name="score")
app.add_typer(queue.app, name="queue")
app.add_typer(crm.app, name="crm")
app.add_typer(worker.app, name="worker")
app.add_typer(metrics.app, name="metrics")


if __name__ == "__main__":
    app()
