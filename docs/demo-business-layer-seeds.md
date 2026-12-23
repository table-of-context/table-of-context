# Demo Business layer

Choose a Collection and follow a Business Object to its Attributes. Look for published relationships that explain how the concepts fit together.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](business-terms.md)

## Context and model

Each domain gets a public Collection named **<Data Domain> Business Model**. All Objects and Attributes are created through the shared Business Term services, owned and published by an existing enabled Lead Data Steward in the exact domain. Definitions describe business meaning, effective dates and realistic operational rules. Attribute properties include synthetic examples and explicit demo context. These are catalogue definitions; they do not install executable insurance, banking or HR rules.

| Data Domain | Six Business Objects |
| --- | --- |
| Customer | Customer Profile; Customer Relationship Record; Customer Consent Record; Contact Preference Record; Customer Interaction Record; Customer Household |
| Finance | Ledger Account Record; Accounting Journal Entry; Accounting Journal Line; Financial Reporting Period; Cost Centre Record; Account Reconciliation Record |
| Human Resources | Workforce Person Record; Employment Agreement Record; Workforce Position Record; Workforce Assignment Record; Workforce Absence Record; Workforce Skill Profile |
| Information Technology | Application Portfolio Record; Technology Platform Record; Managed Configuration Item; Technology Service Record; Technology Change Record; Technology Incident Record |
| Reinsurance | Reinsurance Treaty Record; Reinsurance Counterparty Record; Treaty Coverage Layer; Ceded Premium Record; Ceded Claim Record; Reinsurance Recovery Record |
| Risk | Enterprise Risk Register Entry; Risk Assessment Record; Risk Control Record; Control Assessment Record; Operational Risk Incident Record; Risk Remediation Record |
| Banking | Banking Account Record; Savings Account Record; Mortgage Agreement Record; Loan Account Record; Bank Payment Order; Booked Banking Transaction |
| Life & Pensions | Life Policy Record; Life Policy Participant Record; Life Policy Coverage Record; Life Premium Schedule; Beneficiary Nomination Record; Pension Entitlement Record |
| Non-Life | Non-Life Policy Record; Insured Property Record; Non-Life Coverage Record; Non-Life Claim Record; Non-Life Claim Reserve; Non-Life Claim Payment |
| International | International Business Unit Record; International Legal Entity Record; Country Operation Record; Regional Product Record; Local Regulatory Requirement Record; Country Reporting Submission |

Every model contains eighteen explicitly defined characteristics, three per Object. Examples include Consent Purpose Code and Consent Decision Status for Customer, Journal Debit/Credit Amounts for Finance, Assigned Weekly Hours and Assignment Full-Time Equivalent for HR, Monthly Service Availability for IT, Treaty Attachment and Recovery Amounts for Reinsurance, Control Effectiveness and Residual Risk for Risk, Mortgage Principal and Loan-to-Value for Banking, Monthly and Annualized Premium for Life & Pensions, Claim Reserves and Payments for Non-Life, and Local Reporting Currency and Country Submission Period for International.

Names, examples and organizational codes are fictional.

## Relationships

Each domain starts with 30 new assertions:

- Eighteen Attribute → Object `part_of` assertions: an attribute is a characteristic of its modeled entity. The inverse display reads “has part”.
- Five meaningful Object → Object assertions, such as Savings Account `is_a` Banking Account, Journal Line `part_of` Journal Entry, Recovery `related_to` Ceded Claim, and Booked Transaction `derived_from` Payment Order.
- Six Object → existing Business Term `related_to` assertions, resolved by exact Data Domain and reference Glossary. Existing reference terms may be draft or published; their states and review packages remain untouched. Existing CDE designations on those identities remain attached.
- One Attribute → Attribute assertion per domain: `derived_from` for an actual calculation/input dependency, or `related_to` for contextual associations. A dependency can identify one input without claiming it is the entire calculation; definitions explain the full formula where applicable.

The script uses the four existing glossary-local Starter Kit types (`is_a`, `part_of`, `derived_from`, `related_to`), created only in its own new Collections. It does not add a separate relationship system or change the types or flags of an existing reference Glossary. Cross-Collection references honor both existing permission flags. Assertions are created as proposals and published in exact relationship-only working revisions, following normal authorization and history rules.
