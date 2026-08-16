# Claude Code lane C: report automation and delivery scaffolding

Work only in `/Users/openclaw/Code/growthscore-ops-worktrees/reports` on branch `claude/reports`.

## Objective

Build a safe one-page Growth Score report renderer and config-driven service-module registry. Provide technical scaffolding for reusable client delivery without claiming that a universal website or chatbot has been built.

## Report input

Consume a JSON/Pydantic-compatible snapshot with:

- prospect display name and source platform
- score, version, scan timestamp, evidence coverage
- 0-4 ordered gaps
- for each gap: code, observed fact, evidence IDs/URLs, approved mechanism-language key, optional bounded next step
- unknowns and blockers

Use the data and evidence contracts in `docs/SYSTEM_SPEC.md`.

## Report output

- single-page responsive HTML suitable for browser print-to-PDF
- machine-readable JSON snapshot stored beside the HTML
- evidence references visible in the report or a compact appendix
- deterministic file naming from prospect ID and scan ID, never raw untrusted shop text

The renderer must refuse prospect-facing output when:

- score is null
- publication eligibility is false
- website status is unverified
- evidence coverage is below 0.70
- a gap has no evidence
- a language key is unknown
- text contains unsupported dollar impact, guarantee, or prohibited claim tokens

Do not implement PDF binaries or a browser service unless needed for a bounded local test. HTML is the canonical output.

## Language boundary

Approved human-facing language will live under `business/report-language.yaml` or JSON. The renderer substitutes only approved language keys and escaped factual values. It must not use an LLM to generate report prose.

Create a starter language schema and fixture text clearly labeled draft if the final file does not yet exist. Do not make causal traffic, conversion, revenue, or ROI claims.

## Delivery module registry

Implement a config schema and registry for:

- website build/template
- SEO implementation
- GBP setup
- social content workflow
- ad account setup
- chatbot/agent deployment
- ongoing reporting

Each module records version, supported configuration, prerequisites, deliverables, exclusions, expected operator-hour range, evidence/verification checklist, and maintenance obligations.

Implement a scope-fit command or service that compares a proposed client scope with registered capabilities and returns:

- `templated_fit`
- `configuration_needed`
- `custom_build_review`
- unsupported requirements
- estimated standard hours from configuration, clearly labeled an estimate

Do not build a production storefront, deploy a chatbot, connect ad accounts, or create external resources in this lane. Create interface boundaries and one local example configuration. Full site/chatbot builds require separate requirements and approval.

## Client metrics template

Support exactly three configured client-report metrics. Require each metric to define source, formula, period, owner, and verification status. Reject more than three.

## Required tests

- publication-gate refusals
- evidence required for every gap
- HTML escaping and safe filenames
- prohibited-claim detection
- deterministic output
- no LLM or network dependency
- module registry validation
- custom-build review when scope falls outside templates
- maximum three metrics
- fixture HTML smoke assertions

## Boundaries

- No database or platform adapter implementation.
- No outreach sending.
- No external network, credentials, browser login, account creation, deployment, purchase, Git push, or publication.
- Do not edit `DECISIONS.md`.

## Verification and final report

Run lint/tests and render one fixture report. Return files changed, exact commands, test counts/outcomes, local fixture output path, refused-invalid fixture evidence, module registry summary, and remaining UNVERIFIED items. Do not commit.
