# GROWTHSCORE-OPS decisions, assumptions, and results

This is the running operating record. Entries are append-only except for factual corrections, which must preserve the superseded statement and explain the correction.

Status labels:

- `VERIFIED`: confirmed by direct inspection or cited source
- `DECISION`: chosen operating rule
- `ASSUMPTION`: testable planning premise
- `UNVERIFIED`: not confirmed and prohibited from presentation as fact
- `BLOCKED`: cannot proceed on the current path
- `RESULT`: completed output with evidence

## 2026-08-16 16:36 EDT

### Workspace

- VERIFIED: `/Users/openclaw/Code/growthscore-ops` did not exist before this run.
- VERIFIED: `/Users/openclaw/.hermes/workspace/INBOX/growthscore-ops` did not exist before this run.
- DECISION: canonical implementation directory is `/Users/openclaw/Code/growthscore-ops`.
- DECISION: the explicit user destination `/Users/openclaw/.hermes/workspace/INBOX/growthscore-ops` overrides the normal vault rule that active execution belongs under `projects/`.
- DECISION: this file is canonical in the implementation repository and exposed inside the requested Obsidian folder.
- RESULT: repository rules, project README, and Obsidian index were created.

### Execution model

- VERIFIED: Claude Code 2.1.233 is installed at `/Users/openclaw/.local/bin/claude`.
- VERIFIED: `claude auth status --text` reported login through a Claude API account for `djm385@gmail.com`.
- DECISION: all implementation, test execution, data-pipeline work, scoring logic, adapters, network collectors, CLI, database, report automation, and technical delivery scaffolding go to Claude Code.
- DECISION: Hermes owns the schema contract, claim policy, business writing, current-source research, orchestration, and review synthesis.
- DECISION: parallel Claude writers use separate Git worktrees and Kanban cards. One writer per worktree.
- DECISION: no worker may push, publish, deploy, access credentials, send outreach, buy an item, create an account, or mutate an external service.

### Product semantics

- DECISION: Growth Score means digital readiness. Higher is better.
- DECISION: internal Outreach Priority ranks prospects. It is separate because a low Growth Score can represent a strong fixable opportunity.
- DECISION: momentum affects Outreach Priority only. It never affects Growth Score.
- DECISION: “highest-score subset” in the operating brief is implemented as highest Outreach Priority, with high-intent eligibility also requiring high platform-relative momentum and strong evidence coverage.
- DECISION: a failed search or request is `unknown`, never proof that a capability is absent.
- DECISION: unknown criteria do not become top gaps.
- DECISION: publish or prefill outreach only when the owned-website criterion is verified, evidence coverage is at least 70%, every stated gap has evidence, and the scan is fresh.
- DECISION: the report shows score version, scan date, and evidence coverage.
- DECISION: Growth Score v0.1 weights are owned website 30, basic SEO 25, email capture 20, GBP when relevant 15, and responsiveness where observable 10.
- DECISION: a point-in-time sales, follower, or review count cannot be labeled velocity. Velocity requires two comparable observations or an official windowed metric.
- DECISION: GBP is a gap only after verified local or physical relevance and a verified absence check through an authorized source or manual observation.
- DECISION: responsiveness is unknown unless an official indicator or explicitly authorized manual test exists. The system cannot send a test message.
- DECISION: “real keywords” is implemented as descriptive, non-placeholder product/service copy. The public scan cannot establish search demand, rankings, or traffic loss.

### Claims and marketing

- DECISION: prohibited unsupported wording includes “revenue you are losing,” “traffic you are losing,” “guaranteed growth,” “money left on the table,” and causal conversion claims from public observations.
- DECISION: accurate default wording describes the observable fact and mechanism. Example: “The sampled product page had no meta description. Adding a page-specific description gives search engines and link previews a clearer summary. This scan does not estimate traffic impact.”
- DECISION: a report can give directional categories such as discoverability, conversion path, owned-audience capture, or operator time. Dollar impact requires private analytics, a baseline, and an attribution method.

### Storage and operation

- DECISION: SQLite is the default local database. The design accepts a Postgres database URL.
- UNVERIFIED: Postgres compatibility until Claude runs an integration test against a live Postgres instance.
- DECISION: the always-on requirement means an idempotent incremental worker loop with restart-safe jobs, bounded schedules, and a one-shot recovery command. It does not mean uncontrolled continuous scraping.
- DECISION: default tests use fixtures and make no network calls.

### Platform access and research

- BLOCKED: managed Firecrawl search is unavailable. Tool output reported no configured Firecrawl endpoint and no usable Nous Portal paid credits.
- DECISION: use the permitted Tavily MCP fallback once for static official-source discovery. Label it as Tavily, not Nous-managed Firecrawl.
- UNVERIFIED: exact official API availability, scopes, and platform ToS boundaries for Etsy, Whatnot, eBay, Instagram, and TikTok until official documentation is retrieved and reviewed.
- DECISION: unavailable authorized collection produces a structured blocker plus official-API or manual-import alternative. Claude must not build login-gated or ToS-violating scrapers.

### Commercial assumptions

- ASSUMPTION: sellers with observable momentum and a verified fixable presence gap will accept a score-led free report often enough to support a managed-service acquisition channel.
- ASSUMPTION: templated delivery can preserve or increase MRR per delivery hour as clients are added.
- DECISION: both assumptions require measured validation. The first review gate is 100 delivered reports; conversion below 15% triggers diagnosis of the report or pitch before more volume.
- DECISION: MRR per delivery hour is the primary recurring-service discipline metric. Acquisition time and founder build time remain visible as separate metrics.

### External-action boundary

- DECISION: no prospect contact, follow-up, purchase, filing, payment, account creation, public posting, or deployment is authorized in this build session.
