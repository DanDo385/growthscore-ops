"""`growthscore-ops db ...`: initialize and migrate the database."""

from pathlib import Path

import typer
from alembic import command
from alembic.config import Config as AlembicConfig

from growthscore_ops.cli.context import cli_settings

app = typer.Typer(help="Initialize and migrate the database schema.")

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _alembic_config() -> AlembicConfig:
    cfg = AlembicConfig(str(_REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_REPO_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", cli_settings().database_url)
    return cfg


@app.command("init")
def init() -> None:
    """Create/upgrade the schema to the latest migration (safe to re-run)."""
    command.upgrade(_alembic_config(), "head")
    typer.echo(f"Database ready at {cli_settings().database_url}")


@app.command("upgrade")
def upgrade(revision: str = typer.Argument("head")) -> None:
    """Upgrade the database to a specific revision (default: head)."""
    command.upgrade(_alembic_config(), revision)
    typer.echo(f"Upgraded to {revision}")


@app.command("downgrade")
def downgrade(revision: str = typer.Argument(...)) -> None:
    """Downgrade the database to a specific revision."""
    command.downgrade(_alembic_config(), revision)
    typer.echo(f"Downgraded to {revision}")


@app.command("current")
def current() -> None:
    """Show the current applied migration revision."""
    command.current(_alembic_config(), verbose=True)
