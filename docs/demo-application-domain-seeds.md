# Demo Application Domains and enterprise Unity Catalog

Open **Enterprise Unity Catalog demo** to see how one platform can serve several Data Domains. Technology and IT Services owns the platform. Catalog rules assign Assets to the appropriate domain. This synthetic source has no live credentials.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](delegated-source-mappings.md)

## Application Domains and catalog rules

| Data Domain | Application Domain | Published catalog pattern |
| --- | --- | --- |
| Customer | Customer Applications | `customer_*` |
| Finance | Finance and Accounting | `finance_*` |
| Human Resources | Workforce Management | `hr_*` |
| Information Technology | Technology and IT Services | `it_*` |
| Reinsurance | Reinsurance Management | `reinsurance_*` |
| Risk | Risk Management | `risk_*` |
| Banking | Banking Services | Exact names for the Banking demo catalogs |
| Life & Pensions | Life and Pensions Administration | `life_*` |
| Non-Life | Non-Life Insurance Management | `nonlife_*` |
| International | International Business Management | `international_*` |
| Belgium | Belgium Business Applications | `be_*` |
| Czechia | Czechia Business Applications | `cz_*` |
| Greece | Greece Business Applications | `gr_*` |
| Hungary | Hungary Business Applications | `hu_*` |
| Poland | Poland Business Applications | `pl_*` |
| Romania | Romania Business Applications | `ro_*` |
| Slovakia | Slovakia Business Applications | `sk_*` |
| Spain | Spain Business Applications | `es_*` |

Each logical inclusion combines scan admission and Data Domain assignment. A
mandatory source exclusion keeps `banking_quarantine` outside the Banking
inclusion while retaining its Data Domain assignment. Three Filter Groups delegate Banking, Customer and Finance exclusions to explicit
existing demo users, each connected to exactly one stable inclusion key.
[Delegated source mappings](delegated-source-mappings.md#offline-enterprise-demo-inventory)
explains how to interpret exclusions and unmatched catalogs.
