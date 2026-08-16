# Score-led outreach

Status: draft for human approval
Sending authority: none

Every message must be generated from a publication-eligible scan. Bracketed variables require verified evidence. The system must suppress a template when any required variable or evidence link is missing.

## Lane strategy

### Volume

Use one score and one verified gap. The first message asks permission to share the one-page report. It does not list services, estimate financial impact, or imply that a failed lookup proves absence.

### High intent

Reserve for prospects that meet the high-intent rules in `docs/SYSTEM_SPEC.md`. Add one manually checked detail that proves the note is specific. Buying an item is optional, human-approved, and commercially genuine. A purchase does not create permission to move platform support or transactions off-platform.

## Volume templates

### 1. Owned website

> Ran [shop_name] through our Growth Score using the verified links on [platform]. You scored [score]/100. Biggest gap: those links do not lead to an owned website. Want the one-page breakdown?

Required evidence: verified source-profile links and verified owned-website status.

### 2. Email capture

> Ran [shop_name] through our Growth Score. You scored [score]/100. Biggest gap: the pages scanned had no email signup, so visitors had no visible way to join an owned list. Want the one-page breakdown?

Required evidence: sampled URLs and a verified negative email-capture observation.

### 3. Page metadata

> Ran [shop_name] through our Growth Score. You scored [score]/100. Biggest gap: [sample_page] had [missing_title_or_meta]. That leaves the page without a clear search or link-preview summary. Want the breakdown?

Required evidence: exact sampled URL and missing field. “Search or link-preview summary” describes function, not lost traffic.

### 4. Product copy

> Ran [shop_name] through our Growth Score. You scored [score]/100. Biggest gap: the sampled [product_name] page does not identify [missing_product_detail] in its visible copy. Want the one-page breakdown?

Required evidence: exact product URL and deterministic missing-detail reason. Do not call this keyword research.

### 5. Google Business Profile

> Ran [shop_name] through our Growth Score. You scored [score]/100. Your site mentions [verified_local_signal], but the authorized check found no matching Google Business Profile. Want the one-page breakdown?

Required evidence: verified local relevance and a verified negative authorized GBP observation. Do not use this template for an unknown or search miss.

### 6. Responsiveness

> Ran [shop_name] through our Growth Score. You scored [score]/100. Biggest gap: the verified response-time signal was [observed_response_time], outside the scan’s [target_band] band. Want the one-page breakdown?

Required evidence: official response-time indicator or an approved manual test. No automated test message.

## High-intent messages

### Without a purchase

> [specific_product_or_brand_observation] stood out when I reviewed [shop_name]. I also ran the shop through our Growth Score: [score]/100. The clearest gap is [one_verified_gap]. I made a one-page breakdown with the evidence. Want it?

### After an approved purchase

> I bought [item_name] and [truthful_product_note]. I also ran [shop_name] through our Growth Score: [score]/100. The clearest gap is [one_verified_gap]. I made a one-page breakdown with the evidence. Want it?

A purchase note must be true. Do not imply product satisfaction before receipt and use.

## Follow-ups

### Day 3

> Following up on the [score]/100 Growth Score for [shop_name]. The report shows the evidence behind [one_verified_gap] and the limits of the scan. Should I send it?

### Day 8

> Last note on the [shop_name] Growth Score. I can send the one-page evidence and top gaps if it would be useful. If not, I will close this out.

Any reply or opt-out cancels remaining follow-ups.

## Suppression rules

Do not draft or send when:

- publication eligibility is false
- score or scan date is stale
- evidence coverage is below 70%
- the named gap lacks evidence
- the contact route is prohibited by platform rules
- the prospect opted out, replied, converted, or is suppressed
- the message would exceed the channel’s allowed use or imply a causal financial outcome
