# Demo Tags and assignments

Select a Tag to find related records across the catalogue. Compare the shared vocabulary with the Tags assigned in a single Data Domain.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](tags.md)

## Global vocabulary

| Tag | Slug | Color |
| --- | --- | --- |
| GDPR | gdpr | `#dce1ff` |
| Personal Data | personal-data | `#dceee3` |
| Sensitive Data | sensitive-data | `#f6dce5` |
| Critical Data | critical-data | `#fadbd9` |
| AI Ready | ai-ready | `#e9dcfa` |
| Machine Learning | machine-learning | `#e0dcf7` |
| Customer Analytics | customer-analytics | `#d2eee7` |
| Regulatory Reporting | regulatory-reporting | `#f4e6cb` |
| Data Quality | data-quality | `#cdeef4` |
| Master Data | master-data | `#d9e5f4` |
| Reference Data | reference-data | `#ece8e2` |
| Finance | finance | `#fff0c2` |
| Risk Management | risk-management | `#f0dfce` |
| Operational Reporting | operational-reporting | `#dbe9d0` |
| Real-Time | real-time | `#d4edef` |
| Legacy | legacy | `#e3e3ea` |
| Under Review | under-review | `#f8e5cc` |
| Data Integration | data-integration | `#dae9f2` |

The colors provide at least 4.5:1
contrast with dark text. Real-Time, Legacy and Under Review remain unused because
the seed definitions establish none of these conditions.

## Deterministic distribution

These are baseline counts for the declared seed entities, excluding any additional
manual assignments. They are computed from source definitions, not a database dump.

| Type | Seed entities | Tagged | Tagged proportion | Assignments | Untagged | Untagged proportion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Data Products | 15 | 9 | 60% | 22 | 6 | 40% |
| Use Cases | 40 | 20 | 50% | 42 | 20 | 50% |
| Data Assets | 353 | 114 | 32.3% | 176 | 239 | 67.7% |
| Glossaries | 25 | 10 | 40% | 18 | 15 | 60% |
| Business Terms | 200 | 90 | 45% | 112 | 110 | 55% |
| Total | 633 | 243 | 38.4% | 370 | 390 | 61.6% |

Most tagged entities have one to three Tags. The Customer Profile Product has four,
and the curated silver customer table has five. Customer/consent classifications
connect all five types through GDPR. Finance and risk selections connect relevant
Products, scenarios and vocabulary; predictive risk and fraud scenarios share AI
Ready and Machine Learning. Calendar columns are Reference Data. Asset selection
is eight named tables and their 106 declared columns, with extra personal/consent
classification on explicitly identified fields. Other Assets remain untagged.
