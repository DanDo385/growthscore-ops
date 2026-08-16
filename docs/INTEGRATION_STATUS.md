# Integration status

Status: BLOCKED, component-level baseline only
Date: 2026-08-16

## Verified in the merged worktree

Claude Code executed:

```text
uv lock
uv sync --all-groups
uv run ruff check .
uv run pytest -q
```

Final observed results:

- dependency lock resolved 25 packages
- environment checked 23 packages
- Ruff: `All checks passed!`
- pytest: `241 passed in 5.10s`
- report claim scanning accepts explicit negated limitations such as "does not guarantee" while retaining the positive-guarantee prohibition
- four component packages coexist under one root project:
  - `growthscore_ops`
  - `growthscore_sources`
  - `growthscore_reports`
  - `growthscore_delivery`

## Blocking missing contracts

The following required integration artifacts do not exist and were not executed:

1. Source-to-core bridge from `growthscore_sources.contracts.AdapterResult` into core prospect, momentum, observation, evidence, and blocker persistence.
2. Core-to-report snapshot builder that preserves unknowns, includes evidence references, and refuses unpublished or low-coverage scans.
3. Approved outreach template loader/renderer for `business/outreach-templates.json`, including strict variable/evidence gates, under-60-word enforcement, and `send_enabled=false`.
4. Literal worker `--once` interface. The existing `worker tick` is one-shot, but the requested flag was not implemented.
5. Consolidated integration tests under `tests/integration/`.
6. Fixture-only end-to-end smoke script covering source ingestion through scoring, queueing, outreach draft, report, CRM cadence, analytics, delivery build, and refusal paths.
7. Final `git diff --check`, bounded secret scan, CLI help checks, and delivery CLI command in the integrated tree.

## Operating boundary

Do not use this branch for live prospect scoring or outreach. Component tests are green; end-to-end evidence is absent.

No platform API, GBP/Google, email endpoint, hosting, browser, PostgreSQL service, prospect contact, purchase, message, or deployment was exercised.

## Unverified

- live platform API access, permissions, scopes, eligibility, rate limits, and ToS interpretation
- live PostgreSQL compatibility
- accuracy on real prospects
- production report browser rendering
- production static-site deployment, forms, analytics, accessibility, legal content, and indexing
- end-to-end score/outreach/report/CRM/analytics data integrity
- secret-scan result for the merged tree

## Resume target

One bounded Claude Code task should implement only the seven missing contracts above, run the existing 241 tests plus integration tests, execute the fixture smoke script and refusal paths, perform the final repository checks, and return exact evidence. Do not repeat lane research or component construction.
