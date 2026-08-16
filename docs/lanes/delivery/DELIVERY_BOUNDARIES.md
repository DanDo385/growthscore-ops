# Delivery boundaries

## What this module does

- validates one versioned client configuration
- generates a responsive static catalog site
- generates home, catalog, collection, product, about/contact, FAQ, policy-link, 404, sitemap, and robots output
- renders configured marketplace purchase links
- renders Product and Organization or eligible LocalBusiness structured data from configured fields
- renders email capture only when endpoint, consent, and privacy configuration are complete
- provides a deterministic approved-answer FAQ widget with human handoff
- records generated files and a configuration hash in a manifest
- verifies hashes and structural output requirements

## What this module does not do

- cart or checkout
- payment collection
- inventory, pricing, or availability synchronization
- customer accounts or authentication
- order lookup, changes, cancellations, or refunds
- outbound messaging or automated posting
- review collection or generation
- live analytics or hidden tracking
- free-form LLM or AI answers
- domain purchase, hosting setup, DNS changes, or production deployment
- regulatory, tax, legal, privacy, consent, or accessibility certification
- search, traffic, conversion, revenue, or ranking guarantees

## Required wording

Call the support component an "approved-answer FAQ widget with human handoff."

Do not call it an AI agent, autonomous customer-service agent, chatbot that can answer anything, or order-support automation.

Describe the site as a static owned catalog that links to configured purchase destinations. Do not imply that this module replaces marketplace checkout or synchronizes commerce operations.

## Custom-build triggers

Route the request to `CUSTOM_BUILD_REVIEW` for:

- native cart or checkout
- custom payment flows
- inventory or order-system integration
- authenticated customer data
- personalized or free-form AI responses
- live support messaging
- custom CMS or unsupported content source
- multilingual/localized operation
- regulated product logic
- unusual product configurators
- migration from unclean data
- custom analytics, consent, identity, loyalty, or subscription systems

No custom-build request may be sold as part of this standard module until scope, security, maintenance, delivery hours, and rollback are reviewed.
