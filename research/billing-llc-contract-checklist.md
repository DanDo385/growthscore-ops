# Billing, entity, and contract operating recommendation

Research date: 2026-08-16
Route: Tavily MCP fallback after classified Nous Tool Gateway / Firecrawl failure
Scope: official U.S. and Florida sources where available

## Decision

Use Stripe Invoicing for one-time setup invoices and Stripe Billing for recurring retainers. Do not build custom billing. Stripe’s current support page lists 0.4% per paid one-time invoice for Starter and 0.5% for Plus. Recurring Billing starts at 0.7% of recurring transactions. Those product fees exclude payment processing; Stripe’s cited starting U.S. card rate is 2.9% plus $0.30.[1]

Use the GROWTHSCORE-OPS database and CLI aggregation for revenue events, delivery hours, MRR, and MRR per delivery hour. Do not build a separate visual dashboard until actual operations expose a recurring decision the CLI cannot answer. This is an operating recommendation, not an external fact.

Use accounting software and tax treatment selected with a CPA. GROWTHSCORE-OPS will record operational invoice summaries and metrics, not maintain a bookkeeping ledger or perform client bookkeeping.

## Billing setup

1. Create the Stripe account in the legal entity’s name after the entity, EIN, and business bank account are ready.
2. Keep the business as merchant of record. Clients pay GROWTHSCORE-OPS directly.
3. Use one-time invoices for Audit and Setup.
4. Use recurring subscriptions or recurring invoices for Ongoing Ops and the base portion of Growth.
5. Calculate rev share outside Stripe from the signed attribution schedule, then invoice the reconciled amount with supporting detail.
6. Require client-paid ad spend and third-party subscriptions to stay in client-owned accounts.
7. Store Stripe customer, invoice, subscription, and payment identifiers in the CRM. Do not store card data.
8. Reconcile refunds, chargebacks, credits, and failed payments before reporting collected revenue.
9. Export records to the accounting system chosen with the CPA.

UNVERIFIED: the final Stripe product configuration, ACH economics, sales-tax automation, accounting integration, and dispute settings until an account is created and current account-specific pricing and availability are reviewed.

## Florida LLC checklist

No filing is authorized by this report.

### Formation

- Confirm the business name and whether a fictitious name is needed.[unverified]
- File Florida Articles of Organization and designate the required registered agent. Florida currently lists a $100 filing fee plus a required $25 registered-agent fee, for a $125 total.[2]
- Adopt an operating agreement even for a single-member LLC. The exact terms require legal review.[unverified]
- Keep formation documents, ownership records, resolutions, contracts, and annual filings in a company record set.

### EIN and banking

The IRS says an EIN is free directly from the IRS. It also directs an LLC or corporation to form through the state before applying, and limits online applications to one EIN per responsible party per day.[4][5]

- Apply directly through IRS.gov after formation.
- Open a separate business bank account.
- Use the legal entity name and EIN consistently on contracts, invoices, W-9s, and payment accounts.
- Do not mix personal and company receipts or expenses.

### Annual report

Florida currently lists the LLC annual report fee as $138.75 and the amount received after May 1 as $538.75.[2] The state’s 2026 page says a $400 late fee applies after 11:59 p.m. Eastern on May 1, 2026, and annual reports must be filed by the third Friday in September to avoid administrative dissolution.[6]

Operating rule: schedule internal review by March 1 and filing by April 1. Those are internal control dates, not statutory deadlines.

### Beneficial ownership reporting

Do not follow older articles that state every domestic LLC must file a BOI report. FinCEN’s current page says it is applying the March 2025 interim-rule exemptions and will not enforce BOI penalties against U.S. citizens, domestic reporting companies, or their beneficial owners. It identifies covered foreign entities separately.[3]

Operating rule: recheck FinCEN’s current page with counsel at formation and after any rule change. Do not file or decline to file from a cached checklist alone.

### Tax, licenses, and registrations

Determine federal tax classification, estimated-tax obligations, Florida tax registration, local business-tax receipt requirements, and treatment of mixed service/software work with a CPA and local counsel.[unverified]

Confirm whether any client deliverable creates sales-tax, communications-tax, advertising, employment, or marketplace-facilitator obligations before invoicing.[unverified]

## Insurance checklist

An LLC creates some separation between personal and business assets, but the SBA states that the protection has limits. Its business-insurance guide identifies general liability and professional liability as relevant categories for businesses and service providers.[7]

Request broker quotes for:

- professional liability or technology errors and omissions
- cyber/privacy coverage
- general liability
- media liability if social content and advertising work become material
- workers’ compensation and employment coverage before hiring

UNVERIFIED: required limits, exclusions, premium, subcontractor treatment, contractual-liability coverage, and whether a combined technology E&O/cyber policy fits this business. Review the actual policy, not only a certificate.

## Contract and counsel checklist

Have licensed counsel review the service agreement and rev-share addendum before use. The review should cover:

- correct legal entity and governing law
- SOW and change-order structure
- client-owned account and approval rules
- product-claim, advertising, consent, privacy, and platform responsibilities
- confidentiality, data processing, security incidents, subprocessors, and retention
- ownership and license treatment for client work and reusable modules
- payment, suspension, late fees, taxes, refunds, and termination
- warranty disclaimer, liability cap, indemnities, and insurance alignment
- no performance guarantee
- revenue-share baseline, attribution, refunds, audit rights, caps, disputes, and post-termination tail
- independent-contractor and subcontractor terms

UNVERIFIED: whether Florida-specific professional-services, advertising, privacy, automatic-renewal, or revenue-share provisions require additional language for the final customer mix.

## Dashboard decision

Do not build a custom visual dashboard now. The core technical lane already owns the database and aggregate query for the required metrics. A visual dashboard becomes justified when all three conditions hold:

1. the CLI report has been used for at least two monthly closes;
2. a recurring user needs self-service access; and
3. a named decision requires a visual or drill-down the CLI cannot provide.

Until then, custom UI creates maintenance work without improving the primary metric.

## Immediate approval-gated actions

- choose and clear the legal business name
- have Florida counsel review the agreement and rev-share structure
- have a CPA confirm tax classification and registrations
- obtain insurance quotes
- file the entity
- obtain EIN and business bank account
- create Stripe and accounting accounts

None of these external actions were performed.

## Sources

[1] https://support.stripe.com/questions/stripe-invoicing-pricing — Stripe Invoicing pricing
    > "Stripe Billing provides flexible recurring billing logic. Fees start at 0.7% of recurring transactions, which include any recurring invoices."
    > "Stripe Invoicing offers two pricing tiers: Invoicing Starter at 0.4% per paid invoice for businesses with simpler invoicing needs and Invoicing Plus at 0.5% per paid invoice for businesses with more advanced invoicing requirements."
    > "Stripe payment processing starts at 2.9% + $0.30 for card payments and has lower fees for non-card payment methods."
[2] https://dos.fl.gov/sunbiz/forms/fees/llc-fees — Florida LLC fees
    > "Total Fee For New Florida/Foreign LLC$ 125.00"
    > "Annual Report (& Supplemental Fee)$ 138.75"
    > "Annual Report (Received after May 1)$ 538.75"
[3] https://www.fincen.gov/boi — FinCEN Beneficial Ownership Information Reporting
    > "FinCEN is applying all exemptions and deadline extensions in the interim final rule as of March 21, 2025, and will further not enforce any beneficial ownership reporting penalties or fines against U.S. citizens or domestic reporting companies or their beneficial owners."
[4] https://www.irs.gov/businesses/small-businesses-self-employed/employer-id-numbers — IRS Employer identification number
    > "You can get an EIN for free directly from the IRS in minutes. Apply online."
[5] https://www.irs.gov/businesses/small-businesses-self-employed/apply-for-an-employer-identification-number-ein-online — IRS Get an employer identification number
    > "You can apply for only 1 EIN per responsible party per day."
[6] https://dos.fl.gov/sunbiz/manage-business/efile/annual-report — Florida File Annual Report
    > "Annual reports are due by the third Friday in September to avoid administrative dissolution."
    > "Any profit corporation, limited liability company, limited partnership or limited liability limited partnership annual report filing will have until 11:59 PM EST on Friday May 1, 2026, before a $400 late fee is assessed."
[7] https://www.sba.gov/business-guide/launch-your-business/get-business-insurance — SBA Get business insurance
    > "A limited liability company (LLC) or a corporation status can protect your personal property from lawsuits. However, that protection has limits."
