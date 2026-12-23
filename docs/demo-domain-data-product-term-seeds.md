# Demo Data Product–Business Term relationships

Open a Product and inspect its linked Terms. Compare Products with different levels of business context before deciding whether a definition is missing.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](data-products.md)

## Deterministic maturity and term plan

Maturity is declared per canonical Data Domain. Finance and Banking (the
canonical Banking domain has seed key `bank`) are high maturity. Life & Pensions
and Non-Life are medium-high; Customer, Reinsurance and Risk are medium; Human
Resources, Information Technology and International are low. Each country is
medium tier and explicitly links four valid same-country Terms per Product,
preserving the original twenty-Product plan and its intentional gaps.

The table lists the existing Business Terms assigned by the seed, grouped by
their owning glossary. An empty selection is intentional and represents an
unlinked low-maturity Product.

| Data Domain | Tier | Data Product | Existing glossary: Business Terms |
| --- | --- | --- | --- |
| Customer | medium | Customer 360 Profile | Customer & Party: Person, Prospect, Organisation |
| Customer | medium | Customer Consent & Preferences | Customer & Party: Person, Organisation |
| Finance | high | Financial Performance & Planning | Financial Accounting: Financial Transaction; Financial Position: Asset, Liability, Equity, Reserve, Investment, Financial Position, Solvency Ratio |
| Finance | high | General Ledger & Reconciliation | Financial Accounting: Financial Transaction; Financial Position: Asset, Liability, Equity |
| Human Resources | low | Workforce Overview | Workforce: Employment Contract, Work Assignment |
| Human Resources | low | Workforce Capacity & Skills | Workforce: Absence, Working Hours |
| Information Technology | low | Application & Platform Portfolio | Infrastructure & Cloud: Technology Platform, Infrastructure Component |
| Information Technology | low | Technology Service Operations | No Business Terms assigned |
| Reinsurance | medium | Reinsurance Treaty Portfolio & Exposure | Reinsurance Contracts: Reinsurance, Ceding Company, Retention, Reinsurance Coverage, Reinsurance Premium |
| Reinsurance | medium | Reinsurance Premiums & Recoveries | Reinsurance Risk & Finance: Counterparty, Counterparty Exposure; Reinsurance Contracts: Reinsurance Premium |
| Risk | medium | Enterprise Risk Exposure | Risk Management: Risk Event, Risk Owner; Operational Risk & Compliance: Operational Risk |
| Risk | medium | Risk Controls & Incidents | Operational Risk & Compliance: Operational Risk, Compliance Risk, Fraud Risk; Risk Management: Risk Event |
| Banking | high | Banking Accounts & Products | Savings & Banking: Bank Account, Savings Account, Account Holder, Banking Transaction, Deposit |
| Banking | high | Mortgage, Lending & Payments | Mortgages & Lending: Loan, Principal Amount; Savings & Banking: Bank Account, Account Holder |
| Life & Pensions | medium-high | Life & Pensions Portfolio | Life Insurance: Life Insurance Product; Pensions: Pension Product |
| Life & Pensions | medium-high | Life Benefits & Policy Servicing | Life Insurance: Sum Assured, Life Insurance Product |
| Non-Life | medium-high | Non-Life Policy & Coverage | Non-Life Products: Non-Life Insurance Product, Non-Life Policy, Property Insurance, Motor Insurance, Insured Object |
| Non-Life | medium-high | Non-Life Claims Payments & Reserves | Claims & Coverage: Coverage Limit, Deductible; Non-Life Products: Non-Life Policy, Insured Object |
| International | low | Enterprise Reference Data | No Business Terms assigned |
| International | low | Organizational & Legal Entity Reference | International Organisation: Legal Entity, Operating Entity |

This plan produces shared, semantically appropriate domain terms with
product-specific concepts as well as distinct term sets for the two high-tier
Products in each domain. Its intended distribution includes rich coverage,
moderate and sparse coverage, and an intentionally unlinked Product.
