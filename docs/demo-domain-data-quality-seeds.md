# Domain Data Quality demo

Compare two Assets with different monitoring histories. Check the date of the latest result before interpreting the score.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](data-assets.md)

## Monitoring profiles

Selections are deterministic and spread over each domain's declared table
inventory, including its declared Products. Fields are resolved through the preceding
technical seed's stable identities and actual containment links, not inferred
from a domain-like table name.

| Canonical domain | Tier | Tables | Monitored | Active checks |
| --- | --- | ---: | ---: | ---: |
| Finance | High | 12 | 11 | 75 |
| Banking | High | 8 | 7 | 46 |
| Life & Pensions | Medium-high | 10 | 9 | 52 |
| Non-Life | Medium-high | 10 | 9 | 52 |
| Customer | Medium | 10 | 7 | 27 |
| Risk | Medium | 10 | 7 | 27 |
| Reinsurance | Medium | 10 | 6 | 24 |
| Human Resources | Low | 8 | 3 | 6 |
| Information Technology | Low | 10 | 4 | 8 |
| International | Low | 12 | 4 | 8 |

The original ten-domain plan retains 325 active checks, 345 checks total,
67 monitored tables and 33 unmonitored tables. Each country adds 24 active
checks, plus one paused and one deprecated check with retained evidence.
Across eighteen domain portfolios this is 517 active checks and 553 checks in total.
The country profiles cover consent, premium collection, reporting completeness,
reconciliation, claim intake/reserves, renewals, customer matching and service channels;
these are fictional country scenarios, not assessments of actual operations.
Important original-domain tables receive up to ten active controls, while
some sparse tables have just one.

Functional names and definitions reference actual identifiers and fields, with
completeness, uniqueness, freshness and positive-identifier controls. The seed
uses the existing `table-of-context-demo` provider convention, not a fictional live
Soda integration. Measurements and thresholds use percentages, duplicate/invalid
record counts or hours as appropriate; technical errors have no fabricated
numeric measurement. Weights and severities vary, with critical controls limited
to selected identifier failures. Their modest numeric weight makes the
critical-failure override visible even when the remaining passing checks would
otherwise produce an amber or green score.

## History and scoring

The initial calendar covers 90 UTC dates, ending at midnight of the reference
date. Mature tables have ten observations, medium tables six, and low-maturity
tables four, with missing/stale scenarios intentionally skipping observations.
This produces hundreds of executions and a few thousand results, not daily
runs for every check.

`--reference-time 2026-10-28T12:00:00+00:00` can provide an explicit cutoff for
reproducible validation. Future cutoffs are rejected. The default uses the
current UTC time. Initial execution identities preserve the original calendar;
later-date reruns append weekly and latest-date observations rather than
rebuilding historical snapshots. Same-day reruns add no duplicate evidence.

Each assessment reflects the results available at that point in time. A new snapshot appears only when the evidence changes.

Stable high, improving, declining, volatile, coverage-improving, persistent poor,
critical-failure, missing, stale, failed and cancelled scenarios are explicit.
Each country uses its own deterministic profile and the same 90-day window;
the existing dense-history phase reuses its provider identities and preserves
immutable results on same-day reruns.
Evidence is evaluated under the existing policy: 80% usable coverage is needed
for known status; critical failures override the numeric score. Ordinary
fortnightly observations have a 21-day evidence freshness interval, while
deliberately weak-evidence tables use 24 hours. An observation-freshness rule's
measured source age is separate from evidence eligibility.

No scores or RAG colors are inserted directly. Current and historical direct
assessments use the same scoring rules as other Assets. Database quality uses the
existing physical-containment aggregation; the original Catalog/Schema
placeholders no longer contain these tables and therefore do not acquire
quality through lineage or invented links. Products use their existing
equal-weighted linked-Asset projection. Domain overviews retain their existing
all-Asset denominator, including unmonitored columns and namespace Assets;
their coverage percentages therefore differ from table-monitoring percentages.
