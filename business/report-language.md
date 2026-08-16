# Growth Score report language

Status: approved draft language for renderer integration

## Header

# [shop_name] Growth Score: [score]/100

Scanned: [scan_date]
Score version: [score_version]
Evidence coverage: [coverage_percent]

This score summarizes the digital-readiness signals that were verified in the scan. It does not predict revenue, traffic, conversion lift, or future growth.

## What the score covers

The scan checks for an owned website, basic on-page SEO, email capture, a Google Business Profile when local presence is relevant, and customer-service responsiveness where a valid signal is observable. Momentum helps decide which shops to scan first. It does not change the score.

## Gap blocks

Use 0 to 4 blocks. Never pad the report to reach three gaps.

### NO_OWNED_WEBSITE

Observed: [observed_fact]

Why it matters: An owned website gives the brand a destination it controls for its catalog, analytics, customer education, and voluntary email signup. Marketplace and social profiles remain useful acquisition channels.

What a fix could affect: channel resilience, catalog depth, measurement, and owned-audience capture.

Limit: This scan does not show how many buyers would use an owned site or how much revenue it would produce.

### SEO_TITLE_GAP

Observed: [observed_fact]

Why it matters: The title element gives search engines and browsers a concise label for the page. A page-specific title can make the page’s subject clearer.

What a fix could affect: crawl interpretation, search-result labeling, and browser usability.

Limit: A title change does not guarantee indexing, rankings, clicks, or sales.

### SEO_META_DESCRIPTION_GAP

Observed: [observed_fact]

Why it matters: A page-specific meta description can give search engines and shared links a clearer summary. Search engines may choose different text.

What a fix could affect: result and link-preview clarity.

Limit: A meta description is not a ranking or traffic guarantee.

### SEO_PRODUCT_COPY_GAP

Observed: [observed_fact]

Why it matters: Descriptive product copy helps shoppers and machines identify the item, material, use, style, or category. It can also reduce avoidable pre-purchase questions.

What a fix could affect: product understanding, query relevance, and support workload.

Limit: The public scan does not establish keyword demand or conversion impact.

### SEO_PRODUCT_STRUCTURED_DATA_GAP

Observed: [observed_fact]

Why it matters: Valid Product structured data gives eligible systems a machine-readable description of product fields such as name, price, currency, and availability.

What a fix could affect: machine interpretation and eligibility for supported rich-result features.

Limit: Valid markup does not guarantee a rich result, ranking, click, or sale.

### NO_EMAIL_CAPTURE

Observed: [observed_fact]

Why it matters: A clear voluntary signup creates a permitted path for visitors to join an audience the brand can contact directly. Consent language and suppression controls remain required.

What a fix could affect: list growth, repeat communication, and lifecycle marketing coverage.

Limit: The scan cannot estimate signup rate, list quality, deliverability, or email revenue.

### GBP_MISSING_WHEN_RELEVANT

Observed: [observed_fact]

Why it matters: A Google Business Profile can surface verified business information for local-intent searches when a shop offers pickup, appointments, fairs, a studio, a store, or a service area.

What a fix could affect: local discovery, directions, hours, and contact clarity.

Limit: GBP is irrelevant for some online-only sellers. A listing does not guarantee local rankings or visits.

### SLOW_RESPONSE_OBSERVED

Observed: [observed_fact]

Why it matters: Long response delays can leave product, shipping, or policy questions unresolved during a purchase decision or support issue.

What a fix could affect: answer consistency, handoff time, and service workload.

Limit: One response observation does not establish the seller’s normal service level or quantify conversion impact.

## Unknowns and limitations

The scan could not verify:

[unknowns_list]

Unknown means the evidence was unavailable, inaccessible, stale, or outside the authorized scan. It does not mean the capability is absent.

## Closing

The report identifies observable gaps and the evidence behind them. If [shop_name] wants help fixing one, the next step is a scoped review of the existing platform, access, analytics, and operating constraints. Any impact estimate requires that private baseline.

## Prohibited renderer language

Reject or require manual review for:

- guaranteed growth or ranking
- revenue, traffic, or conversions “being lost”
- money “left on the table”
- unsupported best-in-class or competitor claims
- dollar impact generated from public observations
- a claim that a missing tag caused a business outcome
- “no website,” “no GBP,” or “no email” without verified negative evidence
