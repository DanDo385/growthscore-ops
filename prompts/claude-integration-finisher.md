# Final integration finisher

Work only in this current integration worktree. Do not inspect lane branches again. Do not spawn subagents. Do not use web/network tools. Do not add optional features.

## First action: execute

Run the merged environment and tests immediately:

```sh
uv lock
uv sync --all-groups
uv run ruff check .
uv run pytest -q
```

Record exact failures. Fix demonstrated failures. Do not discard tests to make the suite pass.

## Missing required contracts

After the first execution, implement only these missing integration contracts if they do not already exist.

### 1. Sources to core bridge

Create a small explicit bridge under `src/growthscore_ops/integrations/` that:

- accepts `growthscore_sources.contracts.AdapterResult`
- maps platform identity, momentum observation, source observation, and blocker/evidence records into core service inputs
- preserves `unknown` and `unverified`; never maps either to `verified_false`
- does not silently convert a snapshot count into velocity
- makes no network call
- gives the caller a structured blocker result for disabled official API mode

### 2. Core to report snapshot

Create a builder that:

- consumes one core prospect/scan/evidence state
- emits `growthscore_reports.models.ProspectReportSnapshot`
- emits only verified gap codes with evidence references
- keeps unknown criteria in the unknown section
- refuses unpublished or sub-70%-coverage scans
- uses `business/report-language-approved.json`

### 3. Outreach renderer

Create a loader/renderer for `business/outreach-templates.json` that:

- validates `status == approved`
- requires publication-eligible score data
- selects only a template whose required gap code and evidence requirements are satisfied
- refuses missing variables instead of inserting blanks or invented copy
- verifies rendered messages stay under 60 words
- creates review-only drafts with `send_enabled` fixed to false
- supports six volume templates, two high-intent templates, day-3 and day-8 follow-ups
- performs no send, purchase, message, or external action

### 4. Literal one-tick worker interface

Provide and test a literal `--once` option on the worker loop or equivalent top-level worker command. Keep the existing bounded tick/loop behavior.

### 5. Consolidated integration tests and smoke

Add one focused `tests/integration/test_contracts.py` if needed. Cover:

- fixture AdapterResult to core mapping with unknown preservation
- scoring publication gate
- queue/lane assignment independent from the Growth Score
- approved outreach draft rendering and missing-evidence refusal
- report snapshot and HTML/JSON rendering
- invalid/low-coverage report refusal
- CRM day 0/day 3/day 8 follow-up behavior
- analytics aggregation including MRR/hour, top gap, failure reason
- static storefront valid build plus invalid fixture refusal
- no live network, send, purchase, or deployment call

Create `scripts/integration_smoke.py` if absent. It must use temporary paths and fixture-only data to prove:

1. fixture/manual source ingestion
2. evidence persistence and score computation
3. queue/lane decision
4. review-only outreach prefill
5. one-page report render
6. CRM event/follow-up lifecycle
7. analytics output
8. static storefront valid build/verify
9. low-evidence refusal, unknown-not-gap refusal, invalid storefront refusal, and send-disabled refusal

It must print a compact deterministic summary with no invented prospect facts.

## Final execution gate

Run all of the following after fixes:

```sh
uv lock --check
uv run ruff check .
uv run pytest -q
uv run python scripts/integration_smoke.py
uv run growthscore-ops --help
uv run growthscore-ops worker --help
uv run growthscore-ops worker loop --help
PYTHONPATH=src python3 -m growthscore_delivery validate fixtures/delivery/valid_shop.json
```

Also run:

- `git diff --check`
- a bounded repository search for likely secrets, private keys, tokens, credentials, and non-placeholder connection strings
- `git status --short`

Do not connect to PostgreSQL, platform APIs, Google/GBP, email endpoints, hosting, or browser services. Mark those UNVERIFIED.

## Completion response

Return:

- files added/changed
- exact command outputs and pass/fail counts
- smoke summary
- blockers/refusal behavior observed
- secret-scan result
- exact UNVERIFIED list
- model used, turn count, cost, permission denials, and whether the turn cap was reached
