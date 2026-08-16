# Claude Code lane D: deployable static storefront and approved-FAQ module

Work only in `/Users/openclaw/Code/growthscore-ops-worktrees/delivery` on branch `claude/delivery`.

## Objective

Build two real, config-driven delivery modules that are safe to reuse before a client-specific commerce stack is selected:

1. a static owned catalog/storefront that links purchase CTAs to existing marketplace product URLs;
2. a deterministic FAQ/support widget that answers only from approved configured content and exposes a human-contact path.

These are deployable artifacts, not claims that a full checkout or autonomous customer-service agent exists.

## Product boundary

- No payment collection, cart, checkout, order mutation, account lookup, messaging, or live deployment.
- No free-form LLM generation, embeddings, external AI API, analytics network call, or hidden tracking.
- No marketplace scraping or API calls.
- No invented products, claims, testimonials, reviews, availability, pricing, shipping, or policies.
- No domain purchase, hosting account, email provider, or third-party service setup.
- A product CTA may only use a configured, validated `https` destination controlled by the client or an approved marketplace.
- An email signup form is rendered only when a configured HTTPS form endpoint, consent text, and privacy URL are all supplied. Otherwise render an honest disabled/omitted state.
- Local-business fields and LocalBusiness JSON-LD are rendered only when verified local configuration is explicitly enabled.
- The FAQ widget matches approved question aliases/keywords to fixed approved answers. Unknown questions produce the configured human-handoff message. It must never synthesize an answer.
- All public output must escape untrusted configuration and reject unsafe URLs or raw HTML.

## Required inputs

Define and validate a versioned JSON configuration with:

- `schema_version`
- `site`: name, legal/display name, description, canonical HTTPS URL, logo/image URLs, theme tokens, contact path
- `platform_links`: platform, profile URL
- `products[]`: id, name, description, image URL, price display string, availability display string, marketplace purchase URL, optional verified attributes
- `collections[]`: id, name, product IDs
- `policies`: shipping, returns, privacy URL, terms URL; values can be absent and must then be omitted rather than invented
- `email_capture`: enabled, HTTPS endpoint, consent text, privacy URL, success/error copy
- `local_presence`: enabled, verified evidence reference, public address/service area/hours only when approved
- `faq[]`: id, approved question, aliases/keywords, fixed approved answer, source/reference, review date, escalation flag
- `human_handoff`: label, HTTPS/contact URL or mailto URL, service-hours text
- `analytics`: disabled by default; only inert documented placeholders, no network integration in this lane

Provide one valid fixture and multiple invalid fixtures proving refusal of unsafe URLs, raw HTML/script content, missing consent/privacy fields, unverified local mode, orphan product IDs, duplicate IDs, and unsupported schema versions.

## Required outputs

A deterministic build command must generate a self-contained static directory with:

- accessible responsive HTML/CSS/JavaScript
- home, catalog/collections, product pages, about/contact, policy links, 404
- unique title/meta description, canonical URL, Open Graph fields
- Product JSON-LD on product pages only from configured fields
- Organization or LocalBusiness JSON-LD according to verified configuration
- sitemap.xml and robots.txt
- marketplace CTA links with clear destination labels
- email capture only under the complete configuration gate
- deterministic FAQ widget with fixed answers and human handoff
- build manifest recording config hash, module version, generated files, and verification status

No generated `dist/` output should be committed. Add `.gitignore` for generated output, caches, environments, local config, secrets, and logs.

## CLI

Provide commands or scripts for:

- `validate <config>`
- `build <config> --out <dir>`
- `verify <dir>`

A clean local run must validate, build, and verify the valid fixture. Invalid fixtures must fail closed before writing output.

## Tests

Use Python 3.12 and preferably the standard library so the module is offline and low-maintenance. Tests must cover:

- schema and required-field validation
- URL schemes, destination allowlist mechanism, path traversal, duplicate/orphan IDs
- HTML/JSON-LD escaping and script-injection refusal
- email capture gate
- local presence evidence gate
- deterministic output
- unique titles/canonicals and expected JSON-LD
- FAQ exact/alias/keyword match, ambiguous match refusal, unknown handoff, no synthesis path
- accessibility basics: labels, heading order, alt text requirement, keyboard-operable FAQ controls
- generated manifest and config hash
- valid build plus representative invalid refusals
- static structural proof of no network/LLM/payment/order mutation dependency

Run the complete offline test suite and a fixture-backed validate/build/verify smoke flow. Report exact commands, counts, generated path, and failures fixed.

## Documentation

Write:

- module README with config field table and local commands
- `DELIVERY_BOUNDARIES.md` stating what the modules do and do not do
- deployment handoff checklist that requires client-owned hosting/domain access and explicit approval
- maintenance checklist and custom-build triggers

## Accuracy and security

- Treat all sample data as fixture data.
- Label performance, accessibility, SEO, browser, hosting, and production deployment UNVERIFIED unless directly exercised.
- Do not claim the static site improves traffic, conversion, revenue, or independence from marketplace policies.
- Do not claim the FAQ widget is an AI agent. Accurate wording: "approved-answer FAQ widget with human handoff."
- Never include secrets, credentials, real prospect data, or live endpoints.

## Final response

Return:

- files changed
- exact verification commands and test counts
- fixture build path
- demonstrated refusal cases
- confirmed module capabilities
- custom-build triggers and remaining UNVERIFIED items
- actual model used, turns, and permission denials

Do not commit and do not edit `DECISIONS.md`.
