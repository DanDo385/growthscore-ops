# Operating review loop

Status: operating draft

## Data required

Claude-built aggregation must provide, for the selected period:

- prospects scored
- initial messages sent
- human replies and reply rate
- free reports delivered
- paid conversions and report-to-paid conversion
- ending MRR
- active-client recurring delivery and maintenance hours
- MRR per delivery hour
- acquisition hours and founder build hours as separate fields
- most common verified top gap
- top failure reason
- results by source platform, lane, score band, module, and client type where sample size permits

## Synthesis format

### 1. Result

State the few changes that affect a decision. Do not repeat the full metric table.

### 2. Diagnosis

Separate:

- observed result
- plausible mechanism
- competing explanation
- missing evidence

Do not call a correlation causal.

### 3. Decision

Choose one of:

- hold the process
- change the report
- change the outreach copy or channel
- change qualification
- narrow a service module
- raise pricing
- require client self-service or subcontracting
- pause or remove a client type
- investigate a measurement failure

Name the owner and the next review sample.

## Adjustment gates

### Report-to-paid conversion

Before 100 delivered reports: report the observed rate and sample size. Do not treat the 15% target as statistically settled.

At 100 or more delivered reports, if conversion is below 15%:

1. Stop treating added outreach volume as the default fix.
2. Segment by lane, platform, score band, top gap, and report delivery method.
3. Review whether the score is trusted, the gap is useful, the report gives enough evidence, the call to action is clear, and the paid offer follows logically.
4. Audit delivered reports and initial messages for unsupported claims or weak personalization.
5. Run one bounded change and define the next sample before resuming scale.

### MRR per delivery hour

Compare comparable closed periods. If client count rises and MRR per delivery hour is flat or lower:

1. rank added hours by client and service module
2. identify exceptions, revisions, support, meetings, content volume, reporting, and custom integrations
3. separate onboarding spikes from recurring maintenance
4. identify the module or client type that broke the template
5. narrow scope, standardize, reprice, subcontract, or exit the work

A larger client count is not progress when recurring delivery economics deteriorate.

## Quality controls

- every outreach and report claim traces to evidence
- unknown is never reported as absent
- no public scan produces a dollar-impact claim
- opt-outs suppress future drafts
- replies cancel follow-ups
- refund and return data true up revenue metrics
- metric definitions remain stable within a test period
- custom work is tagged before hours are incurred

## Review cadence

- weekly: funnel, evidence failures, overdue follow-ups, and delivery exceptions
- monthly: MRR, MRR per delivery hour, module/client economics, data quality, and pricing
- after 100 reports: formal pitch/report diagnostic if conversion is below threshold
- after each material module change: verify tests, hours, client acceptance, and maintenance burden
