# Use Case portfolio overview

## Endpoint and selection contract

New additive endpoints:

- `GET /use-cases/overview` — existing enabled-user authentication and catalogue reads.
- `GET /public/use-cases/overview` — existing public-entry policy and Product visibility.

The dedicated read response supplies page items, `total`, offset/limit and a
full-scope `summary`. It avoids per-card Product/benefit/DQ calls and leaves existing
list, detail, writes, business-value services and MCP contracts unchanged. No new
schema migration is required by the redesign; it depends on the existing strategic
assessment migration.

Each item includes the existing Case metadata plus safe domain/owner display names,
strategic metadata, `business_value_summary`, `linked_data_product_count`,
`data_quality_exposure` and a batched list of authorized `data_quality_products`.
Cards and List use this same response. Contributor links open existing Product
pages rather than a new investigation workflow.

Query parameters:

| Parameter               | Values                                                                                                                                   |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `search`                | Literal substring across name, description, objective, domain, owner, strategic justification/driver code/name, benefit name/description |
| `domain_ids`            | Repeated Data Domain IDs                                                                                                                 |
| `statuses`              | Repeated `proposed`, `active`, `retired`                                                                                                 |
| `types`                 | Repeated `offensive`, `defensive`                                                                                                        |
| `strategic_importances` | Repeated `critical`, `high`, `medium`, `low`, `unclassified`                                                                             |
| `strategic_drivers`     | Repeated registered driver codes                                                                                                         |
| `quality_statuses`      | Repeated exposure statuses below                                                                                                         |
| `business_values`       | Repeated `quantitative`, `qualitative`, `unregistered`                                                                                   |
| `sort`                  | `name-asc`, `name-desc`, `recent`, `importance`, `annual-value`, `quality`                                                               |
| `offset`, `limit`       | Nonnegative offset; 1–100 rows, default six                                                                                              |

Values are **OR within a dimension and AND across dimensions**. All ordinary and
derived filters apply before totals, KPIs and paging. Strategic driver predicates
use EXISTS; Product and benefit aggregates are independent so joining them cannot
multiply financial amounts or Cases. Distinct visible direct Products contribute
to Data Quality exposure across all lifecycle states eligible under the caller's
established visibility; they are not the contract-based Data Products count.

The browser preserves search, all filters, sort, page and Cards/List in URL state;
changes reset paging, search is debounced, prior requests are cancelled and stale
responses ignored. Additional-filter chips remain visible when More filters is
closed. Cards show six Use Cases per page; List shows up to 50. Switching view
returns to the first page and fetches the corresponding page size while preserving
search, filters and sort. Bookmarked pages use the selected view's page size.

### Sorting

Name uses database catalogue collation; descending affects the name only. Recent
uses updated time descending, then name. Importance orders Critical, High, Medium,
Low, unclassified. DQ orders risk, attention, unmonitored, healthy, no Products.
Every sort ends with stable name/ID tie-breakers as appropriate.

`annual-value` orders single-currency EUR yearly totals descending, with all other
currencies, mixed-currency totals and unavailable values last, then name and ID.
The control explicitly says **Annual value (EUR)**. There is no defensible common
numeric ranking of different currencies without conversion rules.

## Business Value policy

A card shows the oldest quantitative benefit by ID when available, otherwise the
oldest qualitative benefit. It displays the selected record's amount/unit and
recorded period, or qualitative name, with `+N more` for other benefits. This is a
deterministic display policy, not an importance ranking. Exact existing formatting
uses integer cents and now supports exact hundredths of a million. No numeric
aggregation or unit conversion happens in the browser.

Unregistered means **Business value not registered**, never zero. An explicitly
stored zero is displayed as zero. One-off and monthly/quarterly benefits retain
their recorded frequency and are not annualized. Wording is estimate/expected,
never realized; the model does not distinguish realized outcomes.

The portfolio annual KPI sums each eligible quantitative benefit exactly once:
explicitly recurring, **YEARLY**, with an exact supported financial unit `EUR`,
`USD` or `GBP`. Free-text units, symbols, one-offs, monthly/quarterly records and
qualitative benefits are excluded. This conservative initial policy does not infer
that a free-text unit is a currency.

If exactly one eligible currency occurs in the filtered selection, return its
amount and currency. If multiple occur, return an unavailable amount and reason;
there is no implicit FX conversion. No eligible benefits also returns unavailable.
Completeness requires every selected Case to have eligible value and no excluded
benefits. Otherwise a single-currency amount is visibly **Partial**. The response
reports eligible/excluded benefit counts and Cases without eligible value.
Qualitative-only Cases remain legitimate and can be strategically Critical;
partial financial coverage is not a strategic classification failure.

## Data Quality exposure policy

These categories describe potential dependency exposure, **not confirmed business
impact**. They reuse canonical Product RAG, without introducing frontend thresholds.

1. No visible direct Product links → `no_data_products` (**No Data Products**).
2. Any canonical Red Product → `at_risk` (**DQ risk**).
3. Otherwise any Amber Product → `attention` (**DQ attention**).
4. Otherwise any unknown/unmonitored Product → `not_monitored` (**Not monitored**).
5. Only adequately monitored Green Products → `healthy` (**DQ healthy**).

Monitoring gaps include no Assets, any Asset without a valid known assessment,
or aggregate coverage below the canonical minimum. Canonical Product Green may
permit partial Asset coverage; the Use Case still cannot be Healthy while that
gap exists. The contributor retains its actual canonical Green RAG and gap flag.
A fresh critical failure remains Red even when other evidence is missing.

`red_products + amber_products + green_products + unmonitored_products` equals
`total_data_products`. Green here means monitored Green. The separate, overlapping
`monitoring_gap_products` count preserves gaps even on Red/Amber contributors.
Red therefore takes precedence without concealing unmonitored dependencies.
Inactive checks, missing results, stale results and failed executions do not
establish Green. Product scoring reads only current result pointers.

## UI and visual contract

The approved image is preserved at
[the overview reference](design/use-case-overview-reference.jpg). Generated evidence
is stored separately. The layout keeps existing navigation, the existing hero
asset, a compact four-KPI strip, horizontal search/filters, result/view/sort toolbar,
three/two/one-column Cards and footer pagination. The alternate List is a semantic
eight-column table with contained horizontal scrolling.

The overview uses the shared banner header, full-size leading entity icon,
integrated breadcrumb inset and responsive content gutters used by the glossary,
Data Issues and Data Quality landing pages. Branding and page actions share the
desktop row and wrap below the title on narrow screens; the Use Case-specific
message and KPI strip are preserved.

Strategic importance is additional to Type and Status. Unclassified is **Not yet
assessed**. Driver codes sort alphabetically as in the existing assessment response;
the first displayed driver is not a priority claim. Additional drivers are available
through keyboard-operable disclosure. Dependency disclosures show the breakdown,
monitoring gaps and authorized Product links. The existing Ask AI and Create
permissions/navigation are preserved.

The UI has initial KPI/card/List placeholders, stable refresh, no-match/clear,
retryable API and metadata failures, unavailable KPI values after failure, and
truthful missing-value/dependency states. Theme tokens preserve light/dark contrast.
No example KPI values or alternate static page exist in production.
