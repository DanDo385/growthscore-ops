# Claude Code lane B: source adapters and reverse footprint

Work only in `/Users/openclaw/Code/growthscore-ops-worktrees/sources` on branch `claude/sources`.

## Objective

Implement the platform-adapter contracts and reverse-footprint analysis from `docs/SYSTEM_SPEC.md` without violating platform terms or converting missing access into fabricated data.

## Shared contract

Use the exact prospect, evidence, momentum, scan, status, and blocker fields in `docs/SYSTEM_SPEC.md`. Keep this lane independently testable. If the core lane package is unavailable, define a small local protocol/model boundary that can be reconciled later without copying the database layer.

## Platform modules

Create independently runnable modules for:

- Etsy
- Whatnot
- eBay
- Instagram
- TikTok

Every module must support:

1. fixture mode
2. manual JSON/CSV import mode
3. an explicit official-API capability declaration
4. a structured `AUTHORIZED_SOURCE_UNAVAILABLE` blocker when current credentials/scopes or documented access are unavailable

No category filtering.

A point-in-time count must set `is_velocity=false`. Compute velocity only from two comparable stored observations or a documented official windowed metric.

Do not invent endpoints. If official current API behavior is not confirmed in repository research, leave the network client disabled and mark the capability UNVERIFIED with the official documentation URL to confirm.

## Reverse footprint input

- normalized prospect and source profile URL
- source-profile evidence supplied by an adapter/manual import
- zero or more candidate website URLs found in authorized evidence
- optional authorized GBP/manual observation

Do not build a general search-engine scraper. Candidate-domain discovery may use explicit links present in supplied source evidence. An optional provider interface may accept future authorized search results.

## Reverse footprint output

- candidate owned domains with evidence and confidence
- selected owned website state
- sampled URL outcomes
- per-page title/meta/canonical observations
- descriptive product-copy heuristic result with exact reasons
- Product JSON-LD validity and key fields
- email-capture observation without submitting forms
- verified local/physical relevance signals
- GBP state only from an authorized provider/manual evidence
- blocker codes, freshness, and evidence records

## Website fetch constraints

- bounded pages and redirects
- identifying user agent
- timeout, response-size, and content-type limits
- cache interface
- no forms, login, CAPTCHA handling, proxy rotation, private-network targets, or browser automation
- block localhost, link-local, private IP ranges, non-HTTP(S), and credential-bearing URLs
- respect explicit robots/terms policy configuration; default to deny when policy is unresolved

Default tests make no network calls. Use HTML and JSON fixtures.

## Required tests

- independent fixture/manual operation for all five platform modules
- count versus velocity distinction
- failed/blocked fetch is unknown, never absent
- marketplace/social URL does not qualify as an owned website
- title/meta uniqueness and missing-state fixtures
- product-copy heuristic reports reasons and never claims search demand
- valid/invalid Product JSON-LD
- email form detected but not submitted
- local/physical relevance positive, negative, and unknown
- GBP not described as missing without verified relevance and authorized absence evidence
- SSRF and unsafe URL rejection
- bounded page sampling and response limits
- no external network in the default test suite

## ToS and accuracy boundary

Prohibited:

- login-gated scraping
- undocumented private endpoints
- CAPTCHA bypass
- rate-limit evasion
- automated account creation
- direct messages or purchases
- scraping Google Maps/GBP pages
- describing a search miss as a verified absence

Create `docs/PLATFORM_ACCESS_MATRIX.md` with one row per platform. Each row must separate VERIFIED repository evidence from UNVERIFIED items and list the permitted implementation mode. Do not present your model memory as a current ToS fact.

## Boundaries

- Do not implement the core database, CRM, outreach renderer, or report template.
- Do not edit `DECISIONS.md`.
- No credentials, deployment, Git push, or external mutations.

## Verification and final report

Run lint and tests. Return files changed, exact commands, test results, which adapters are fixture/manual-only, every UNVERIFIED API/ToS point, and the integration boundary for lane A. Do not commit.
