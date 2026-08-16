# Static storefront and approved-answer FAQ

Status: reusable delivery module v0.1
Runtime: Python 3.12 or later, standard library only
Production deployment: UNVERIFIED

This module builds a self-contained static catalog site from a validated JSON configuration. Product calls to action link to configured existing marketplace or client-owned HTTPS destinations. The included FAQ widget returns fixed approved answers and a configured human-handoff path.

It does not provide checkout, payments, inventory synchronization, customer accounts, order access, messaging, analytics transmission, or free-form AI responses.

## Configuration

The supported schema version is `1.0`.

Required top-level sections:

- `schema_version`: supported configuration version
- `site`: display/legal identity, description, canonical HTTPS URL, images, theme, and contact path
- `platform_links`: approved marketplace or social profiles
- `products`: IDs, approved copy, image, display price/availability, and purchase URL
- `collections`: collection IDs and existing product IDs
- `policies`: only configured policy text or URLs
- `email_capture`: disabled, or complete endpoint, consent, privacy, and response copy
- `local_presence`: disabled, or verified evidence plus approved local details
- `faq`: fixed approved questions, aliases/keywords, answers, source, review date, and escalation flag
- `human_handoff`: approved contact URL and optional service-hour text
- `analytics`: disabled in this module

See `fixtures/valid_shop.json` for fixture-only sample data. Never treat the fixture brand, products, claims, URLs, prices, availability, policies, or local evidence as real.

## Local commands

Run from this module directory:

```sh
PYTHONPATH=src python3 -m growthscore_delivery validate fixtures/valid_shop.json
PYTHONPATH=src python3 -m growthscore_delivery build fixtures/valid_shop.json --out dist/valid_shop
PYTHONPATH=src python3 -m growthscore_delivery verify dist/valid_shop
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Generated `dist/` output is ignored by Git.

## Verified behavior

The offline fixture suite verified:

- schema and required-field validation
- HTTPS and marketplace destination controls
- unsafe URL, path traversal, raw HTML/script, duplicate ID, orphan ID, unsupported version, incomplete consent, and unverified local refusal
- HTML and JSON-LD escaping
- deterministic output and manifest config hash
- unique titles and canonical URLs
- image alt requirements and basic static accessibility checks
- fixed-answer FAQ matching and unknown-question handoff
- structural absence of network, LLM, payment, and order-mutation dependencies

## Unverified behavior

- production hosting and domain setup
- browser/device rendering beyond structural HTML tests
- live email endpoint behavior and consent compliance
- real analytics integration
- search indexing, rich results, ranking, traffic, conversion, or revenue impact
- client content accuracy, rights, accessibility conformance, and legal-policy sufficiency

Use `DELIVERY_BOUNDARIES.md`, `DEPLOYMENT_HANDOFF.md`, and `MAINTENANCE.md` before any client deployment.
