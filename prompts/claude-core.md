# Claude Code lane A: core pipeline, score, CRM, CLI, analytics

Work only in `/Users/openclaw/Code/growthscore-ops-worktrees/core` on branch `claude/core`.

## Objective

Implement the local operating kernel defined by `docs/SYSTEM_SPEC.md`: typed data model, migrations, Growth Score v0.1, Outreach Priority v0.1, restart-safe jobs, CRM, follow-up cadence, metrics aggregation, and a CLI.

## Required stack

- Python 3.12 compatible
- `pyproject.toml` with a `src/` package
- SQLAlchemy 2.x models and sessions
- Alembic migrations
- SQLite default from `DATABASE_URL`; Postgres-compatible SQLAlchemy types and URL path
- Typer CLI
- Pydantic v2 domain/input-output models where useful
- pytest, including temporary SQLite databases
- Ruff configuration

Do not require Docker or a live Postgres server for default tests. Mark Postgres integration UNVERIFIED in docs unless you actually run a live integration test.

## Exact inputs

Implement services that accept normalized prospect, evidence, momentum-observation, scan, gap, contact-event, follow-up, reply, engagement, revenue-event, and time-entry inputs with the fields and enums in `docs/SYSTEM_SPEC.md`.

Preserve evidence links for every criterion and gap. Failed lookups and missing values are `unknown`, never false.

## Exact outputs

1. Score result:
   - nullable `growth_score`
   - `score_version`
   - per-component points and applicable/observed weights
   - `evidence_coverage`
   - ordered 0-4 gaps
   - publication eligibility and blocker codes
2. Priority result:
   - nullable `outreach_priority`
   - version
   - component values
   - lane or blocker
3. Queue row:
   - prospect identity/platform
   - lane
   - score, coverage, priority
   - top gaps
   - evidence freshness
   - blockers
4. CRM draft context:
   - approved factual template variables only
   - score snapshot and evidence IDs
   - due follow-ups for day 0, 3, and 8
5. Review metrics:
   - prospects scored
   - messages sent
   - human reply rate
   - free reports delivered
   - report-to-paid conversion
   - MRR
   - MRR per delivery hour
   - common verified top gap
   - top failure reason
   - adjustment flags from the spec

## CLI acceptance

Provide commands, with names chosen coherently and documented, for:

- DB init/migrate
- fixture/manual prospect import
- prospect and evidence inspection
- score one prospect
- inspect ranked queue
- prefill an outreach draft without sending
- record a human-approved contact event/reply
- inspect due follow-ups
- aggregate review metrics
- run one worker tick and a bounded incremental loop

The loop must be idempotent and restart-safe. Do not implement an uncontrolled daemon or launchd service in this lane.

## Non-negotiable tests

Cover every minimum test in section 14 that belongs to scoring, storage, jobs, CRM, or analytics. Add explicit regression tests proving:

- momentum cannot change Growth Score
- unknown website blocks publication
- failed evidence cannot become a verified gap
- GBP is excluded when not applicable
- report conversion denominator is reports delivered
- replies cancel day 3/day 8 follow-ups
- MRR-per-hour uses recurring delivery/maintenance hours for the period and reports acquisition/build hours separately

## Boundaries

- No network calls.
- No scrapers or platform clients.
- No report HTML renderer.
- No outreach sending.
- No external account, credential, payment, deployment, Git push, or publication action.
- Do not edit `DECISIONS.md`; Hermes owns the shared running log.
- Update technical docs in your lane where needed, but do not weaken `docs/SYSTEM_SPEC.md` or `AGENTS.md`.

## Verification and final report

Run the formatter/linter and focused/full tests available in the lane. Return:

- files changed
- architecture summary
- exact commands run
- test counts and outcomes
- any failing command
- actual database/CLI smoke outputs with fixture data
- unresolved risks and all UNVERIFIED claims

Do not claim completion from prose. Leave the working tree with the implementation and tests present. Do not commit.
