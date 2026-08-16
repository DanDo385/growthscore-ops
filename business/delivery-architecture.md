# Delivery reference architecture

Status: operating design

The delivery system is a registry of versioned modules configured per client. A proposal selects modules and configuration. Requirements outside the supported configuration enter `CUSTOM_BUILD_REVIEW` before sale.

## Shared control layer

Every client configuration defines:

- client-owned systems and accounts
- enabled module versions
- environment and access roles
- approved claims and content sources
- approval gates
- data sources and up to three metrics
- monitoring, incident, rollback, and offboarding procedures
- standard delivery and maintenance-hour estimates

## Website build/template

Technical implementation is delegated to Claude Code under a separate approved specification. The standard module should support a defined commerce platform, theme/template version, design tokens, catalog schema, approved integrations, analytics hooks, consent configuration, and deployment checklist.

Operator checklist:

- confirm platform, domain ownership, catalog size, variants, inventory source, and migration boundary
- map homepage, collection, product, about, contact, policy, search, cart, and 404 requirements
- reconcile shipping, returns, warranty, privacy, support, and product claims before launch
- keep client as owner of domain, storefront, payments, analytics, and third-party subscriptions
- stage before production
- test desktop and mobile shopper paths without placing a live order unless authorized
- verify rollback and access removal

Custom-build triggers:

- unsupported commerce platform
- custom checkout or payment flow
- custom inventory synchronization
- regulated product logic
- bespoke marketplace integration
- unusual product configurator
- migration with unclean source data
- custom identity, loyalty, or subscription system

## SEO implementation

### Technical checklist

- crawl and sitemap coverage
- indexability and canonical rules
- status codes, redirects, and 404 behavior
- page-specific title and meta-description templates
- one clear H1 and useful heading hierarchy
- Product, Offer, Breadcrumb, Organization, and relevant policy structured data
- stable product URLs and internal links
- image alt metadata from the content source
- page speed and field-data access where available
- Search Console and analytics ownership

### Content checklist

- product name, type, material, dimensions, use, care, fit, origin, and warranty where supported
- collection copy that identifies the actual product set
- no invented keyword demand or search-volume claim
- approved product claims only
- separate observed issue, recommendation, and expected mechanism

Success is correct implementation and measured search behavior over time. Ranking and traffic guarantees are prohibited.

## Google Business Profile setup

Use only when local or physical relevance is verified.

- confirm legal/public business identity and client authority
- confirm eligibility under current Google rules
- use client-owned Google access
- verify name, category, address or service area, hours, phone, website, appointment/pickup details, and attributes
- prepare approved photos and description
- complete the verification method offered by Google
- define review-response and update ownership
- record listing URL, role assignments, and recovery owner

GROWTHSCORE-OPS cannot guarantee verification, reinstatement, ranking, reviews, calls, or visits.

## Social content workflow

1. Monthly brief: objective, channels, products, promotions, inventory, claims, and dates.
2. Content plan: defined number of posts by format and channel.
3. Source package: client assets, permissions, product facts, and required disclosures.
4. Draft: copy, asset, link, campaign tag, owner, and publication window.
5. Review: factual, brand, legal/policy, inventory, and accessibility check.
6. Approval: named client approver.
7. Publish: manually or through an approved scheduler under client-owned access.
8. Measure: only the three signed metrics or channel-level diagnostics supporting them.
9. Reuse: store approved components with license and expiration notes.

No unlimited content or revisions. Customer replies and DMs require separate routing and approval rules.

## Ad account setup

- client owns and pays the ad account
- verify business identity, billing, roles, MFA, and recovery
- define objective, eligible products, geography, audience exclusions, budget, and approval limits
- reconcile product claims, landing pages, shipping, returns, privacy, and consent
- define authoritative purchase event, transaction ID, value, currency, refunds, and deduplication
- verify feed IDs, titles, prices, availability, images, shipping, and returns where shopping feeds apply
- separate brand capture from prospecting
- calculate allowable CAC and target ROAS from client contribution economics
- define stop-loss, scaling, inventory, and margin gates
- launch only after client approval

A visible tag is not proof that purchase measurement works. A test transaction and account-side diagnostics require explicit authorization.

## Chatbot/agent deployment

Technical implementation is delegated to Claude Code under a client-specific specification. Start with the narrowest useful automation.

Required operating controls:

- approved knowledge sources with owners and review dates
- explicit supported intents and prohibited topics
- order/account lookup only through authorized authenticated tools
- source-linked answers where practical
- privacy and retention rules
- prompt-injection and tool-permission controls
- confidence or policy-based escalation
- human handoff and service hours
- logging, sampled answer review, incident pause, and rollback
- test set covering policies, inventory uncertainty, product claims, refunds, and unsafe requests

The agent may draft or answer approved low-risk questions. It cannot invent policies, promise refunds, alter orders, issue legal/medical advice, or take financial actions without separately authorized tools and controls.

## Client reporting

- choose no more than three decision metrics
- define source, formula, period, baseline, owner, and verification state
- reconcile returns and late data
- include one operational decision per metric
- separate observed results from explanations and hypotheses

## Offboarding

- deliver agreed exports and final artifacts
- document open issues and maintenance obligations
- remove Provider users, tokens, and integrations
- return ownership to named client administrators
- confirm recurring third-party costs
- archive or delete data according to contract and retention policy
- preserve only permitted billing, contract, and audit records
