"""`growthscore-ops crm ...`: draft prefill, human-approved contact/reply, cadence."""

from datetime import UTC, datetime

import typer

from growthscore_ops.cli.context import cli_session
from growthscore_ops.domain.enums import (
    ContactEventType,
    ConversionStage,
    FailureReasonCode,
    Lane,
    ReplyClassification,
)
from growthscore_ops.domain.schemas import ContactEventCreate, ReplyCreate
from growthscore_ops.services.crm import (
    build_draft_context,
    due_followups,
    record_contact_event,
    record_reply,
)
from growthscore_ops.services.prospects import get_prospect

app = typer.Typer(help="CRM: draft prefill, human-approved contact events/replies, cadence.")


def _now(value: str | None) -> datetime:
    if value is None:
        return datetime.now(UTC)
    return datetime.fromisoformat(value)


@app.command("draft")
def draft(prospect_id: str) -> None:
    """Prefill an outreach draft context. Never sends anything."""
    with cli_session() as session:
        prospect = get_prospect(session, prospect_id)
        if prospect is None:
            typer.echo(f"No prospect {prospect_id}", err=True)
            raise typer.Exit(code=1)
        context = build_draft_context(session, prospect)
        typer.echo(context.model_dump_json(indent=2))


@app.command("contact")
def contact(
    prospect_id: str,
    event_type: ContactEventType = typer.Option(...),
    channel: str = typer.Option(...),
    operator_approved_by: str = typer.Option(..., help="Human operator who approved this send."),
    occurred_at: str | None = typer.Option(None, help="ISO 8601; defaults to now."),
    template_id: str | None = typer.Option(None),
) -> None:
    """Record a contact event a human has already approved and sent. Does not send."""
    with cli_session() as session:
        prospect = get_prospect(session, prospect_id)
        if prospect is None:
            typer.echo(f"No prospect {prospect_id}", err=True)
            raise typer.Exit(code=1)
        event = record_contact_event(
            session,
            prospect,
            ContactEventCreate(
                prospect_id=prospect_id,
                occurred_at=_now(occurred_at),
                event_type=event_type,
                channel=channel,
                template_id=template_id,
                operator_approved_by=operator_approved_by,
            ),
        )
        typer.echo(event.id)


@app.command("reply")
def reply(
    prospect_id: str,
    classification: ReplyClassification = typer.Option(...),
    conversion_stage: ConversionStage = typer.Option(...),
    occurred_at: str | None = typer.Option(None, help="ISO 8601; defaults to now."),
    contact_event_id: str | None = typer.Option(None),
    failure_reason_code: FailureReasonCode | None = typer.Option(None),
    failure_reason_note: str | None = typer.Option(None),
) -> None:
    """Record an observed reply. Cancels remaining planned follow-ups."""
    with cli_session() as session:
        prospect = get_prospect(session, prospect_id)
        if prospect is None:
            typer.echo(f"No prospect {prospect_id}", err=True)
            raise typer.Exit(code=1)
        record = record_reply(
            session,
            prospect,
            ReplyCreate(
                prospect_id=prospect_id,
                contact_event_id=contact_event_id,
                occurred_at=_now(occurred_at),
                reply_classification=classification,
                conversion_stage=conversion_stage,
                failure_reason_code=failure_reason_code,
                failure_reason_note=failure_reason_note,
            ),
        )
        typer.echo(record.id)


@app.command("followups-due")
def followups_due(
    as_of: str | None = typer.Option(None, help="ISO 8601; defaults to now."),
    lane: Lane | None = typer.Option(None, "--lane"),
) -> None:
    with cli_session() as session:
        for follow_up in due_followups(session, as_of=_now(as_of), lane=lane):
            typer.echo(
                f"{follow_up.id}  prospect={follow_up.prospect_id} day={follow_up.sequence_day} "
                f"due_at={follow_up.due_at.isoformat()} status={follow_up.status.value}"
            )
