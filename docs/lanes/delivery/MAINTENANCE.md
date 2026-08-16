# Maintenance checklist

## Per content change

- update only approved source facts
- update FAQ source/reference and review date
- revalidate the configuration
- rebuild and verify
- compare the manifest and configuration hash
- review changed pages and links before deployment

## Monthly

- check marketplace and contact links
- review displayed prices, availability, policies, and service hours with the client
- review FAQ unknown/handoff patterns supplied by the client, if any
- confirm email consent and privacy text remain current when capture is enabled
- confirm local details remain accurate when local mode is enabled

## Quarterly

- run the full offline test suite
- review supported schema and dependency posture
- review hosting, domain, DNS, and recovery ownership
- inspect accessibility and browser behavior on the client support matrix
- validate structured data with current supported tools
- review FAQ sources, stale answers, escalation, and incident history
- review data retention and access removal

## Incident response

Pause or roll back when:

- a purchase link is wrong or unsafe
- product or policy information is materially wrong
- raw markup or script appears in configured content
- a form sends to an unapproved endpoint
- local details expose incorrect or sensitive information
- the FAQ returns an answer outside the approved mapping
- generated files fail manifest verification
- the hosting environment injects unapproved scripts

Record the incident, affected version/hash, detection time, client impact, containment, correction, approval, and redeployment evidence.

## Version changes

A schema, output, security-control, or module-version change requires:

- migration notes
- fixture updates
- full tests
- deterministic build verification
- client-specific regression review before upgrade

Production performance, browser conformance, accessibility conformance, legal sufficiency, and business impact remain UNVERIFIED until tested in the client environment.
