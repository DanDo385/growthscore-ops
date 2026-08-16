# GROWTHSCORE-OPS repository rules

## Authority

Dan's operating brief and `docs/SYSTEM_SPEC.md` define the product contract. `DECISIONS.md` is the running record of material decisions, assumptions, blockers, and verified results.

## Accuracy

- Use `verified`, `unverified`, `unknown`, or `not_applicable` explicitly.
- Never infer that a prospect lacks a website, Google Business Profile, email capture, SEO element, or customer-service capability from a failed lookup alone.
- Every prospect-facing claim must link to stored evidence: source URL, observation timestamp, collection method, and relevant excerpt or structured observation.
- Growth Score measures observable digital readiness. It does not predict revenue, growth, sales, or return on investment.
- Momentum signals rank lead priority. They never change Growth Score.
- Do not publish a score when minimum evidence coverage fails.

## Platform and network boundaries

- Prefer official APIs and documented public endpoints.
- Do not implement login-gated scraping, CAPTCHA bypass, rate-limit evasion, undocumented private APIs, automated account creation, or collection prohibited by platform terms.
- If authorized access is unavailable, implement a fixture/manual-import adapter and emit a structured blocker with the official API alternative.
- Network calls must identify the client, use bounded timeouts, honor robots and documented rate limits where applicable, and cache observations.
- Never send messages, make purchases, create accounts, or modify external state.

## Engineering

- Python 3.12 compatible.
- SQLite is the default local store. Keep a documented Postgres-compatible path without requiring Postgres for tests.
- Platform adapters are independently runnable and share typed contracts.
- One active writer per worktree.
- Do not push, publish, deploy, or access credentials.
- Run focused tests and report commands, outputs, changed files, failures, and remaining risks.
- Treat generated reports as drafts until evidence and claim-policy checks pass.
