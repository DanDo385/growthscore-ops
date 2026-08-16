# Claude Code integration and independent verification

Work only in `/Users/openclaw/Code/growthscore-ops-worktrees/integration` on branch `claude/integration`.

## Inputs

Integrate the completed, committed branches:

- `claude/core`
- `claude/sources`
- `claude/reports`
- `claude/delivery`

Main contains the product contract and human business documents. Preserve them as authority:

- `docs/SYSTEM_SPEC.md`
- `business/report-language.md`
- `business/report-language-approved.json`
- `business/outreach.md`
- `business/outreach-templates.json`
- `business/delivery-architecture.md`
- `business/review-loop.md`
- `AGENTS.md`

Do not edit `DECISIONS.md` and do not commit.

## Objective

Produce one coherent, offline-verifiable Python project. Reconcile branches rather than keeping four incompatible root package definitions. Run the complete test suite and an end-to-end fixture smoke flow. Review material claim, evidence, ToS, and security boundaries before declaring success.

## Merge and package rules

- Use the core lane's root `pyproject.toml`, Alembic configuration, database package, and CLI as the base unless execution proves a better compatible structure.
- Include all package trees under root `src/`:
  - core/database/CLI package
  - `growthscore_sources`
  - `growthscore_reports`
  - delivery/static storefront package
- Merge dependencies, scripts, test configuration, Ruff configuration, and package discovery into one root project.
- Preserve all tests. Resolve name collisions by organizing tests into clear lane directories or renaming files. Do not delete failing tests to make the suite pass.
- Add one root `.gitignore` covering environments, caches, generated reports/sites, local databases, logs, secrets, local env files, and build outputs.
- Generated `out/`, `dist/`, temp DB, and cache artifacts must stay untracked.
- Preserve lane documentation, fixtures, access matrix, boundaries, and business JSON files.

## Required integration contracts

### Sources to core

Implement and test a deterministic adapter-to-core ingestion boundary:

- every source record carries platform, handle/shop URL, observed-at timestamp, collection method, evidence status, and raw momentum semantics;
- counts without two dated observations remain snapshots and cannot be labeled velocity;
- `unknown`, `blocked`, `not_observed`, and inaccessible evidence never become verified absence;
- category fields, if present, are carried as descriptive data and never used to filter queue eligibility;
- adapter failure creates an auditable result rather than dropping a prospect silently;
- reverse-footprint findings create evidence records with source URL, observation time, method, confidence, and verification state;
- GBP absence is eligible as a gap only after verified local relevance plus an authorized/manual negative result.

Provide a fixture import command or a documented internal fixture path so the offline end-to-end smoke flow uses the real integration boundary.

### Core to report

Map a publication-eligible core score snapshot into `growthscore_reports` without reinterpreting evidence.

Extend the language schema and renderer so every gap block includes:

- verified observed fact;
- `why it matters` mechanism;
- `what a fix could affect` bounded categories;
- explicit `limit` statement.

Use `business/report-language-approved.json` as the substantive customer-facing source of truth and use the Markdown for review context. Do not generate replacement impact language. No dollar impact, forecasts, guarantees, unsupported competitor claims, or causal business-outcome claims.

Replace or retire the lane's draft report-language JSON so only one approved runtime language source remains. Keep service-module hours and economics explicitly draft/UNVERIFIED.

Report publication must refuse when:

- Growth Score publication gate fails;
- owned-website status is not verified;
- evidence coverage is below 70%;
- a displayed gap has no evidence reference;
- an unknown criterion is presented as absent;
- the selected language key is unknown;
- a prohibited claim is present.

### Score-led outreach

Integrate queue prefill from `business/outreach-templates.json`; use the Markdown for review context and do not generate replacement copy:

- six volume initial templates remain under 60 words;
- each initial message uses score plus one verified gap and lists no services;
- high-intent is based on internal outreach priority, not customer-facing Growth Score;
- every required placeholder maps to current verified evidence;
- unresolved placeholders, stale evidence, suppressed prospects, or failed publication gate prevent generation;
- follow-ups are scheduled at day 3 and day 8 after day 0 initial contact;
- no command sends a message or performs outreach.

### CRM and analytics

Verify the same database stores prospects/evidence/score snapshots plus:

- contact log;
- lane;
- score at contact;
- day 0/day 3/day 8 cadence;
- reply classification;
- conversion stage;
- free report delivery;
- revenue events;
- delivery time entries;
- failure reason.

The period aggregation must output:

- prospects scored;
- messages sent;
- reply rate;
- free reports delivered;
- free-report to paid conversion;
- MRR;
- MRR per delivery hour;
- most common verified top gap;
- top failure reason.

Explicitly handle zero denominators as null/not available, not zero success.

### Always-on worker

Verify:

- a persistent loop polls due scan jobs and records attempts;
- failures back off with bounded retries and persist terminal state;
- stale successful scans are rescheduled;
- `worker --once` processes due work and exits for testing;
- the worker performs no unconfigured network calls in fixtures/tests.

### Delivery modules

Keep the static catalog and approved-answer FAQ module boundaries:

- no checkout, payment, inventory sync, accounts, order mutation, external AI, or live deployment;
- marketplace purchase links are validated configured HTTPS destinations;
- email capture renders only with complete endpoint, consent, and privacy configuration;
- local structured data renders only under verified local configuration;
- FAQ answers are fixed approved text with deterministic matching and human handoff;
- generated artifacts remain untracked;
- do not call the FAQ widget an AI agent.

## Independent review

Inspect code and tests for:

- secrets, credentials, real prospect data, unsafe logging, and secret-like placeholders;
- SQL injection or unsafe dynamic SQL;
- SSRF, private/link-local host access, redirect escape, and `file:`/unsafe URL schemes;
- HTML/JSON-LD/script injection;
- accidental live network calls in tests;
- Google Maps scraping or login-gated/platform scraping;
- unknown-to-false coercion;
- category filtering;
- Growth Score/momentum contamination;
- division-by-zero and stale-evidence behavior;
- deterministic report/site filenames and path traversal;
- timezone-aware timestamps;
- SQLite concurrency assumptions;
- PostgreSQL-only claims without a live test.

Use `git diff` and execution evidence. Do not accept worker self-reports alone.

## Required verification

Run from a clean environment using the root project commands:

1. dependency/environment sync;
2. Ruff check;
3. complete pytest or documented standard-library suite;
4. database migration/init against a temporary SQLite DB;
5. full fixture smoke flow:
   - import or ingest one platform fixture through `growthscore_sources`;
   - ingest authorized fixture-backed footprint evidence;
   - compute/persist a publication-eligible score and top gaps;
   - show the queue and lane;
   - prefill one unsent outreach message with no unresolved placeholders;
   - create contact event and due follow-ups;
   - render the one-page HTML/JSON report;
   - record free-report delivery, paid conversion/revenue, and delivery time;
   - generate period analytics including MRR per delivery hour;
   - run `worker --once` and show clean exit;
   - validate/build/verify the delivery fixture;
6. refusal smoke flow proving at least:
   - below-coverage score/report refusal;
   - unresolved outreach variable refusal;
   - unknown evidence is not a gap;
   - unsafe delivery URL/config refusal;
7. secret scan over tracked content;
8. clean `git status` except intended source changes.

Tests and smoke flows must not make live network calls, send messages, create accounts, publish, deploy, or write outside temporary/generated ignored paths.

PostgreSQL live operation, platform production API access, browser rendering, real email capture endpoints, live hosting, paid accounts, and real-prospect accuracy remain UNVERIFIED unless directly and safely exercised. Do not simulate success.

## Final response

Return:

- merged files and architecture summary;
- exact commands and outputs;
- test/lint counts;
- end-to-end smoke evidence with artifact paths;
- refusal evidence;
- defects found and fixed;
- requirements not met;
- remaining UNVERIFIED items;
- actual model, turns, cost, and permission denials.
