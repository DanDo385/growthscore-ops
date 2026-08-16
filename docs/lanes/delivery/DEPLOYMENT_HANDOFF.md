# Deployment handoff checklist

Production deployment is approval-gated and was not exercised by the module build.

## Client ownership

- client owns the domain, DNS, hosting account, marketplace accounts, email provider, and analytics accounts
- named client administrators and recovery owners are recorded
- provider access is least-privilege and removable
- no credentials or tokens are stored in the repository or configuration file

## Content and rights

- client approves brand name, description, product copy, images, price display, availability display, policies, FAQs, local details, and contact path
- asset ownership or license is documented
- product, safety, origin, warranty, testimonial, and performance claims are verified
- fixture content has been fully replaced
- no placeholder copy remains

## Configuration gates

- canonical production HTTPS URL is final
- every marketplace purchase URL is client-approved
- collection references resolve to configured products
- email capture remains disabled unless endpoint, consent text, privacy URL, success/error copy, sender identity, and suppression process are approved
- local presence remains disabled unless eligibility and evidence are verified
- FAQ answers have source owners and review dates
- unknown questions route to human handoff

## Verification

- validate the final configuration
- build to a staging directory
- run module verification
- inspect the manifest and configuration hash
- review every generated page in supported desktop and mobile browsers
- test keyboard navigation, focus behavior, labels, contrast, images, and zoom
- verify titles, canonical URLs, sitemap, robots, and structured data
- click each external link in staging without placing a live order
- test the email endpoint only with explicit authorization and non-sensitive test data
- confirm FAQ exact, alias, keyword, ambiguous, and unknown behavior
- run privacy, accessibility, legal, and brand reviews appropriate to the client

## Launch

- record client approval and approved artifact hash
- record deployment owner, target, rollback, and maintenance owner
- deploy through the client-owned hosting workflow
- verify HTTPS, canonical host, 404, sitemap, robots, and production links
- preserve the last known-good build and rollback procedure
- do not enable unapproved analytics, forms, integrations, or scripts

## Offboarding

- deliver source configuration and approved build artifacts
- remove provider hosting/DNS access
- return all ownership to named client administrators
- document third-party recurring costs
- archive or delete retained data under the agreement
