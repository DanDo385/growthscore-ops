# GROWTHSCORE-OPS system specification

Version: 0.1.0
Status: implementation contract
Date: 2026-08-16

## 1. Product boundary

The Growth Score is a 0 to 100 measure of observable digital readiness. Higher means the seller has more of the measured owned-presence and discoverability foundations in place.

It is not a forecast of revenue, growth, conversion lift, search traffic, customer lifetime value, or return on investment. The system may explain the mechanism a missing capability affects. It may quantify financial impact only after client analytics provide a defensible baseline and measurement design.

Momentum signals determine which prospects receive a scan first. Momentum never changes Growth Score.

Outreach Priority is an internal number. It ranks momentum plus fixable verified gaps and must never be presented as Growth Score.

## 2. Required states

Use these states wherever evidence can be absent or inapplicable:

- `verified_true`
- `verified_false`
- `partial`
- `unknown`
- `not_applicable`
- `stale`

A failed request, search miss, blocked page, timeout, or missing API credential produces `unknown`. It never produces `verified_false`.

## 3. Canonical entities

### prospect

Required fields:

- `id`: UUID
- `source_platform`: `etsy|whatnot|ebay|instagram|tiktok|other`
- `handle_or_shop_url`: normalized source identifier
- `display_name`: nullable
- `source_external_id`: nullable
- `status`: `discovered|needs_evidence|eligible|queued|contacted|replied|qualified|converted|disqualified|suppressed|stale`
- `lane`: `unassigned|volume|high_intent`
- `created_at`, `updated_at`, `last_scanned_at`

Diagnostic fields:

- `owned_website_status`
- `owned_website_url`
- `gbp_relevant_status`
- `gbp_status`
- `seo_basics_status`
- `email_capture_status`
- `responsiveness_status`
- `response_time_minutes`: nullable
- `growth_score`: nullable integer 0 to 100
- `growth_score_version`
- `evidence_coverage`: nullable decimal 0 to 1
- `top_gaps`: ordered list of 0 to 4 gap codes
- `outreach_priority`: nullable decimal 0 to 100
- `priority_version`

### evidence

Every prospect-facing claim must reference at least one evidence row.

- `id`: UUID
- `prospect_id`
- `field_name`
- `observed_value`: JSON
- `verification_status`
- `source_url`
- `source_platform`
- `collection_method`: `official_api|authorized_public_fetch|manual_observation|authorized_manual_test|import|fixture`
- `observed_at`
- `expires_at`: nullable
- `excerpt`: nullable and bounded
- `content_hash`: nullable
- `collector_version`
- `terms_note`: nullable
- `error_code`: nullable
- `error_detail`: nullable, sanitized

### momentum_observation

- `id`, `prospect_id`, `platform`
- `signal_type`: `sales_count|sales_velocity|follower_count|follower_growth|review_count|review_velocity|engagement_rate|other`
- `value`, `unit`
- `window_start`, `window_end`: nullable
- `is_velocity`: boolean
- `verification_status`
- `evidence_id`
- `observed_at`

A point-in-time count cannot be labeled velocity. Velocity requires two comparable observations or an official windowed metric.

### scan

- `id`, `prospect_id`, `started_at`, `finished_at`
- `status`: `pending|running|completed|partial|blocked|failed`
- `score_version`, `collector_versions`
- `coverage`, `growth_score`
- `blocker_codes`: list
- `error_summary`: nullable, sanitized

### gap

Canonical codes:

- `NO_OWNED_WEBSITE`
- `SEO_TITLE_GAP`
- `SEO_META_DESCRIPTION_GAP`
- `SEO_PRODUCT_COPY_GAP`
- `SEO_PRODUCT_STRUCTURED_DATA_GAP`
- `NO_EMAIL_CAPTURE`
- `GBP_MISSING_WHEN_RELEVANT`
- `SLOW_RESPONSE_OBSERVED`

Fields:

- `code`, `label`, `criterion_weight`
- `severity`
- `evidence_ids`
- `observed_fact`
- `mechanism_text_key`
- `recommended_next_check`

Unknown criteria do not become gaps.

## 4. Growth Score v0.1

### Component weights

- Owned website: 30
- Basic on-page SEO: 25
- Email capture: 20
- Google Business Profile when relevant: 15
- Responsiveness where observable: 10

### Component rules

Owned website:

- `verified_true`: 30
- `verified_false`: 0
- `unknown|stale`: excluded from observed denominator and blocks publication because website status is mandatory

A marketplace storefront, Linktree-style link page, or social profile is not an owned website. A seller-controlled domain with a substantive storefront or brand site qualifies.

SEO applies only when an owned website is verified. If no owned website exists, SEO earns 0 and the top-level website gap takes precedence in the report. If a website exists, score these sampled-page checks:

- Non-empty, page-specific title elements: 7
- Non-empty, page-specific meta descriptions: 5
- Descriptive product/service copy that identifies the item and material/use/category without placeholder text: 6
- Valid Product structured data on sampled product pages where products are sold: 7

The scan does not claim keyword demand, rankings, indexation, or traffic impact without search and analytics data. “Real keywords” is operationalized as descriptive copy, not inferred keyword strategy.

Email capture:

- Visible, functional owned-channel signup form with an explicit marketing disclosure: 20
- Present but function cannot be safely verified: `partial`, 10
- Verified absent on sampled primary pages and footer: 0
- A `mailto:` link alone does not qualify

Google Business Profile:

First determine relevance from verified local or physical signals such as local pickup, a studio/store address, public fairs or markets, service area, or in-person appointments.

- `gbp_relevant_status=verified_false`: criterion is `not_applicable` and removed from the applicable denominator
- `gbp_relevant_status=verified_true` and GBP verified present: 15
- Relevant and GBP verified absent through an authorized source/manual check: 0
- Relevance unknown or GBP lookup unavailable: unknown, excluded from observed denominator and never described as missing

Responsiveness:

Use only an official public response-time indicator or an explicitly authorized manual test. Automated messages are prohibited.

- 60 minutes or less: 10
- More than 60 minutes through 24 hours: 8
- More than 24 through 48 hours: 5
- More than 48 hours: 2
- No response after a documented five-day observation: 0
- Not observed: unknown and excluded from observed denominator

### Normalization and coverage

`applicable_weight` is 100 minus criteria verified as not applicable.

`observed_weight` includes criteria with verified or partial evidence. Unknown and stale criteria do not count.

`raw_points` is the sum of observed component points.

`growth_score = round(100 * raw_points / observed_weight)`.

`evidence_coverage = observed_weight / applicable_weight`.

Publication and outreach require:

- owned website status verified
- evidence coverage at least 0.70
- every top gap linked to evidence
- scan age within configured freshness limits

The report must display the score version, scan date, and coverage. A score below the gate remains nullable externally and the prospect status becomes `needs_evidence`.

## 5. Top-gap selection

Return 3 to 4 gaps when at least that many verified failures exist. Return fewer when fewer are supported. Never pad the list.

Rank by:

1. failed criterion weight
2. direct dependency, with owned website before website SEO
3. prospect context
4. evidence freshness

Do not list child SEO gaps separately when `NO_OWNED_WEBSITE` already explains why site SEO is unavailable. The report can describe SEO as a consequence inside that one gap.

## 6. Outreach Priority v0.1

Normalize momentum within the same platform, signal type, and comparable observation window. Cross-platform raw counts are not directly comparable.

Inputs:

- momentum percentile: 45%
- gap opportunity, calculated as `100 - growth_score`: 35%
- evidence coverage: 15%
- observation recency: 5%

If momentum lacks a comparable cohort or window, mark priority unverified and keep the prospect out of automated lane assignment.

High-intent eligibility:

- outreach priority in the top configured 10% of eligible prospects
- momentum at or above the platform-specific 80th percentile
- evidence coverage at least 0.80
- at least one verified, fixable gap
- no suppression or policy blocker

Volume eligibility:

- publication gate passed
- at least one verified, fixable gap
- valid permitted contact route
- not high-intent and not suppressed

Buying an item is a human-approved high-intent tactic. The system may suggest it. It cannot purchase.

## 7. Platform adapter contract

Each adapter is independently runnable and returns:

- normalized prospect identity
- zero or more momentum observations
- evidence records
- structured blockers
- source-policy note

Adapters must support `fixture` and `manual_import` modes. Official API mode is enabled only with documented authorization and credentials supplied outside the repository.

Prohibited:

- login-gated scraping
- undocumented private endpoints
- CAPTCHA bypass
- proxy rotation or rate-limit evasion
- automated account creation
- collection or outreach that violates platform terms

When compliant collection is unavailable, return blocker code `AUTHORIZED_SOURCE_UNAVAILABLE` with an official API or manual-observation recommendation.

No category filter is allowed in source ranking.

## 8. Reverse footprint contract

Input:

- prospect identity and source profile URL
- authorized public evidence or manual import

Output:

- candidate owned domains with confidence and evidence
- selected owned website status
- sampled pages and fetch outcomes
- title, meta description, product-copy, and Product JSON-LD observations
- local/physical relevance evidence
- GBP status only when checked through an authorized source or manual observation
- email-capture observation
- blockers and freshness

A search miss is unknown. Site checks must use bounded timeouts, limited sampling, caching, an identifying user agent, and robots/terms controls. No forms are submitted.

## 9. CRM contract

### contact_event

- `id`, `prospect_id`, `occurred_at`
- `event_type`: `initial_sent|followup_sent|reply_received|report_sent|call_booked|proposal_sent|won|lost|suppressed`
- `channel`
- `template_id`, `rendered_message_hash`
- `evidence_snapshot_id`
- `growth_score_at_contact`
- `lane_at_contact`
- `operator_approved_by`: nullable

The system pre-fills drafts. Sending remains human-gated.

### follow_up

- `id`, `prospect_id`, `initial_contact_at`
- `sequence_day`: `0|3|8`
- `due_at`
- `status`: `planned|drafted|approved|sent|skipped|cancelled`
- `cancel_reason`

Any reply, suppression, conversion, or explicit opt-out cancels remaining follow-ups.

### reply and conversion

- `reply_classification`: `positive|question|neutral|not_now|negative|opt_out|wrong_contact|automated|unknown`
- `conversion_stage`: `uncontacted|contacted|engaged|report_delivered|discovery|proposal|paid_setup|ongoing_ops|growth|lost`
- `failure_reason`: controlled code plus optional note

### commercial records

- client, engagement, service_module, invoice_summary, revenue_event, time_entry
- no bookkeeping ledger
- recurring revenue stores monthly recurring amount and effective dates
- time entries link to client and service module

## 10. Report renderer contract

Input:

- prospect snapshot
- score and coverage
- 0 to 4 verified gaps with evidence
- approved language keys

Output:

- one-page HTML and printable PDF-ready HTML
- machine-readable JSON snapshot
- claim/evidence appendix or embedded evidence references

Required sections:

- score, version, scan date, coverage
- what was observed
- top verified gaps
- mechanism and bounded value language
- unknowns and limitations
- next-step invitation

The renderer must refuse output when publication gates fail. It must never generate dollar impact from public scan data.

## 11. Service modules and custom-build gate

Maintain a module registry with:

- module code and version
- supported configuration
- prerequisites
- standard deliverables
- excluded work
- expected operator hours
- verification checklist

Before accepting a client, compare requested scope with the registry. Any unmatched requirement is `CUSTOM_BUILD_REVIEW`, with estimated design/build/maintenance hours and explicit approval before inclusion.

## 12. Metrics aggregation

Required period metrics:

- prospects scored
- messages sent
- reply rate
- free reports delivered
- report-to-paid conversion
- MRR
- MRR per delivery hour
- most common verified top gap
- top failure reason

Definitions:

- reply rate = human replies / delivered initial messages
- report-to-paid conversion = prospects reaching a paid stage / free reports delivered
- MRR per delivery hour = active MRR / hours spent delivering and maintaining active recurring clients during the same period

Acquisition and founder build time must be reported separately from delivery hours. Do not hide them; do not mix them into the primary discipline metric.

Adjustment flags:

- After at least 100 free reports, conversion below 15% creates `DIAGNOSE_REPORT_OR_PITCH`.
- When client count rises and MRR per delivery hour is flat or lower across comparable periods, create `TEMPLATE_ECONOMICS_DECLINING` and rank the client/service modules contributing the added hours.

## 13. CLI and always-on operation

Required CLI capabilities:

- initialize/migrate database
- import or discover prospects by adapter
- run one scan
- run an incremental worker loop
- inspect queue with lane, score, coverage, priority, gaps, and blockers
- inspect evidence for one prospect
- render an outreach draft
- record approved contact events and replies
- render a report
- aggregate review metrics

The worker loop must be restart-safe, incremental, idempotent, rate-bounded, and observable. A one-shot command remains available for tests and operator recovery.

SQLite is the default. Postgres uses the same schema through a database URL. Postgres behavior remains UNVERIFIED until an integration test runs against a live Postgres instance.

## 14. Minimum tests

- score component and normalization tests
- unknown versus false behavior
- GBP not-applicable behavior
- publication coverage gate
- no padded gaps
- momentum excluded from Growth Score
- priority normalization and lane assignment
- adapter contract tests with fixtures
- reverse-footprint parser fixtures
- evidence required for prospect-facing claims
- report refusal on unsupported claims
- CRM day 0/3/8 cadence and cancellation
- aggregation formulas and adjustment flags
- SQLite migrations and restart-safe jobs

Network tests are opt-in. Default tests must use fixtures and perform no external calls.

## 15. Acceptance boundary

A technical lane is complete only when Claude Code reports changed files and commands, tests pass in its worktree, the result contains no credential or external-write behavior, and Hermes reviews the diff against this specification. A worker summary alone is not completion evidence.
