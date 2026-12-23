# Table of Context visual design system

Table of Context is a metadata discovery and governance application built with
Vue/TypeScript, FastAPI and PostgreSQL. The current
[shared principles](../../../docs/design/design-principles.md) and
[design philosophy and references](../../../docs/design/design.md) define the
visual contract. Topic guides under `docs/design/` describe implemented patterns;
older mockups convey intent, not additional features or fixed coordinates.

## Token ownership and color roles

- `tokens.css`: shared primitives for color, typography, spacing, borders, radii,
  shadows and motion.
- `themes.css`: semantic light/dark roles.
- `branding-presets.css`: coordinated branding overrides, including Settings previews.
- `WelcomePage.vue`: the existing calm workspace palette scoped to the application.

Use resolved roles such as `--fg-heading`, `--fg-secondary`, `--link-color`,
`--link-hover`, `--standard-action-text`, `--bg-surface`, `--border-default` and
`--focus-ring`. The workspace resolves links/navigation to navy/slate in light
mode and readable light colors in dark mode. The selected brand accent is reserved for identity
and deliberate brand actions. Do not overwrite these roles with brand primitives
inside a routine component. The global navbar is a deliberate brand surface: its
selected underline uses `--navigation-active-indicator` and its hover uses
`--navigation-hover-text` / `--navigation-hover-background` consistently on Discover
and catalogue pages. Page tabs retain `--link-color`. Brand variants remain coordinated through the existing
preset system. Semantic green, amber and red communicate outcomes; entity accents
identify catalogue kinds. Neither meaning replaces the workspace action palette.

## Shared composition

Use `TableOfContextPage` for the page frame, integrated breadcrumb and shared hero.
Simple catalogue identities use its default title/description/brand/actions slots;
rich entity identities retain a custom header. Put additional hero controls in
`hero-after`. `TableOfContextPageContainer` owns the shared content cap/gutters.
Use `TableOfContextDetailLayout` for content/sidebar tracks and existing shared
controls for buttons, badges, search, selection, tables and pagination.

Use [TableOfContextDetailCard](../components/shared/TableOfContextDetailCard.vue) for new
titled detail panels. Follow the [detail card standard](../../../docs/design/design-principles.md#titled-detail-cards)
for title, actions and body spacing. Existing information cards keep their
specialized list styles until their callers migrate.

Use consistent section and metadata typography from the shared scale. Keep
metadata subordinate to entity titles. Prefer thin borders and spacing over
shadows. Preserve the semantic entity icons and circular person avatars. Decorative
artwork stays decorative; titles and descriptions are real HTML.

Source System section navigation is the sole compact-spacing exception: its local
styles use `--space-2` between tabs. Other pages retain the shared `--space-5` gap;
tab padding, typography and interaction states remain unchanged.

Developer Portal overview cards, quickstart and API reference panels use the same
compact hierarchy: 19px semibold panel headings, 16px semibold subsection headings
and 14px regular supporting text, resolved through the shared typography tokens.
Code examples retain their separate monospace presentation.

Use narrow-screen filter disclosure instead of stacking long expanded rails above
results. Preserve applied selections and reset behavior. Let content wrap naturally
and tables scroll within their container. Keep one set of controls and IDs across
responsive modes. Inputs, action menus, comboboxes and tabs retain their distinct
keyboard contracts, accessible names and visible focus. Use explicit labels for
status and never rely on color alone.

## Shared dialogs and pagination

Import [TableOfContextDialog](../components/shared/TableOfContextDialog.vue) and
[TableOfContextPagination](../components/shared/TableOfContextPagination.vue) from
`src/components/shared/`. The Data Use Contract overview demonstrates both.

- Mount a dialog with `v-if` and remove it on `close`. Give it a title. The default
  heading connects the title and optional description to the native dialog.
  If replacing the heading, bind the heading slot's `titleId` to the visible title.
  Use the default slot for the scrolling body and `footer` for actions.
  Use `wide` or `widescreen` only when the content needs it.
- For a choice-only dialog, pass the trigger ID to `initial-focus-id`. Use
  `AppSelect` with `inline-menu` when a single picker needs space for search
  results. Use `ignore-backdrop` to preserve explicit dismissal. Cancel and
  Escape should return to a persistent opener.
- Use `TableOfContextConfirmationDialog` for a decision. Focus starts on Cancel.
  For retryable writes, pass `defer-close`, `busy` and `error`. The caller
  closes the warning after success or cancellation. Disable any additional
  actions during the request. When deletion removes the opener, move focus
  to a persistent list control after refresh.
- Pass `busy` during writes and guard the form's own submit and cancel controls.
  The shell guards Escape, backdrop and its close button, consults registered
  unsaved changes and restores focus and scrolling on unmount. Close nested
  dialogs from the inside out. Existing `tag-dialog` and `tag-button` hooks are
  retained for compatibility. The shell loads shared controls independently of
  Tag management. Standalone cards using those controls import
  [dialog-controls.css](../components/shared/dialog-controls.css) directly.
- For offset paging, pass the current page's row count, the filtered server
  total and a positive page size. Handle the one-based `page` event in the
  page owner. With `hide-single-page`, zero results announce “Showing 0–0 of 0
  products” and one announces “Showing 1–1 of 1 product” without navigation.
  With 21 results at 20 per page, page two requests offset 20 and shows the
  last row. Keep cursor-based workflows separate.

```vue
<TableOfContextPagination
  :offset="offset"
  :count="rows.length"
  :total="total"
  :page-size="pageSize"
  singular="product"
  plural="products"
  :loading="loading"
  hide-single-page
  @page="loadOffset(($event - 1) * pageSize)"
/>
```

## Control styling contracts

[TableOfContextFilterPanel](../components/shared/TableOfContextFilterPanel.vue)
sizes native selects and triggers that opt into `table-of-context-filter-control`.
Use the panel's inherited `--filter-control-height` and `--filter-label-color`.
AppSelect, FilterDropdown and TableOfContextDateField own their text, icons and
truncation. Keep wrapper and child ordering private. The panel owns disclosure,
spacing and Escape after a nested picker has handled its own dismissal.

Import [catalog-actions.css](../components/shared/catalog-actions.css) for
the following existing variants. Use native buttons with an explicit type and
`disabled` during pending operations.

- `secondary-button catalog-secondary` provides the compact 42px minimum
  for Retry and Clear filters on Users and Data Domains.
- `button button-danger button-danger-filled` confirms Data Domain deletion,
  steward removal and agent conversation deletion. Keep each workflow's
  confirmation and authorization checks. Reversible unlink, rejection with a
  reason, outlined user deletion and Settings credential actions retain their
  existing treatments. The danger marker alone does not select a filled style.

Use `--font-weight-semibold` for semibold controls, `--border-width` for
standard outlines and `--line-height-body` for body copy and longer form text.
Decorative lines and compact typography can have distinct measurements.

## Validation and evidence

Inspect retained references before changes, then compare the running page at wide,
intermediate and narrow viewports in both themes. Include long text, keyboard
focus, loading, empty and recoverable error states as applicable. Run checks from
root/client AGENTS.md. Missing assets or browser access are blockers to report,
not grounds to claim a visual match. Store all generated evidence under ignored
project-root `test-results/`; this directory and `docs/` are not evidence archives.

## Reviewing design consistency

Run the advisory inventory from `client/` before changing shared styles. Keep the
JSON outside the source tree. The existing `npm run audit:layouts` command still
provides the page and frame review alone.

```bash
mkdir -p ../test-results/design-review
npm run --silent audit:design > ../test-results/design-review/inventory.json
node --test scripts/design-inventory.test.mjs
```

The report adds `styles` to the layout inventory. It scans Vue style blocks,
static inline styles and standalone CSS under `src/`. Inspect `styles.files` for
file, line, selector, property and value. Compare `styles.counts` by category and
owner. One declaration can appear in several categories. Each file counts once
per category. Missing categories have zero matches.

The four token and palette owners listed above form the foundation group.
Other files in `src/styles/` and `src/components/shared/` form the shared group.
Remaining files form the feature group. These groups describe source locations.
For example, a feature stylesheet may serve multiple editors.

| Review queue         | What to check                                                                                            |
| -------------------- | -------------------------------------------------------------------------------------------------------- |
| literal-font-size    | Compare direct px, rem and em sizes with the intended typography role.                                   |
| pixel-spacing        | Check positive pixel values in margin, padding and gap declarations against the spacing scale.           |
| control-height-range | Identify the element before comparing height or min-height of 40, 42, 44, 46 or 48px with form controls. |
| hex-color            | Verify that hex colors belong to palette definitions.                                                    |
| brand-reference      | Check direct brand token references against identity, action and theme roles.                            |
| role-declaration     | Trace assignments of variables defined in tokens.css or themes.css through their descendants.            |
| deep-override        | Review typography, color, spacing and height rules targeting children through Vue `:deep()`.             |

The scan cannot resolve dynamic bindings, the cascade, computed contrast or
component intent. For example, BusinessTermHero changes the inherited card title
size for compact Business Objects and Attributes. Check the resulting
TableOfContextDetailCard headings in that context before changing the parent.
DataProductForm also changes the creation control height at 700px. Check both
sides of that breakpoint before consolidating the control.

Record the owning feature, reason and regression coverage when reviewing each
candidate. Keep shared defaults, reusable variants, necessary exceptions and
defects distinct. Stylelint continues to check CSS correctness independently.

### Applying the inventory decisions

- Use the default `TableOfContextFilterPanel` rail in a catalogue, `layout="toolbar"`
  for a wrapping embedded inventory and `layout="grid"` for a drawer. Only set
  `:disclosure="false"` when the caller provides its own disclosure. Keep search,
  heading, body and footer geometry inside the panel. Mark flexible fields with
  `table-of-context-filter-panel__field`.
- Use `--action-size-compact` for compact 40px action targets and
  `--action-size-standard` for 44px actions. Keep icon width, height and flex
  basis together. Use `--catalog-control-height` for 42px catalogue pickers and
  `--form-control-height` for actions aligned with editor fields.
- Use `--space-half` for the 2px separation of tight supporting text or compact
  badge insets. Keep normal content on the existing spacing scale.
- Resolve breadcrumb colors through `--breadcrumb-current`, `--breadcrumb-accent`
  and `--breadcrumb-soft-accent`. Branding owns the landing defaults and dark
  palette. The workspace supplies its navigation colors.

| Finding and ownership                                | Decision and reason                                                                                                     | Regression coverage                                                                         |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Shared detail facts and filter slots                 | Shared default. Children supplied by callers need a common reading scale and control alignment.                         | TableOfContextDetailFacts.test.ts, TableOfContextFilterPanel.test.ts, detail-cards.spec.mjs |
| Domain and Asset quality filters                     | Reusable variants. Both Domain inventories need wrapping fields. The Asset detail drawer owns its own Escape handling.  | detail-page-cards.spec.mjs, asset-quality-detail.spec.mjs                                   |
| Last Check status field on mobile                    | Defect corrected. Counts now use their own row so all selects can use the card width.                                   | detail-page-cards.spec.mjs                                                                  |
| Business layer titles and Product creation fields    | Scoped variants. Compact cards and the 700px creation form breakpoint have different density requirements.              | BusinessTermDetailPage.test.ts, CreateDataProductPage.test.ts                               |
| Agent prose and search pagination                    | Local exceptions. Code and citations scale with prose. Search uses labelled previous and next glyphs with a page count. | AgentResponseContent.test.ts, SearchResultsPage.test.ts                                     |
| Landing, dark and workspace breadcrumbs              | Shared default with context overrides. The same navigation must remain legible on distinct surfaces.                    | AppBreadcrumb.test.ts, breadcrumb.spec.mjs                                                  |
| Detail card links, state badges and authored content | Preserve nested roles when reviewing deep selectors. Verify keyboard focus and both themes before removing an override. | detail-cards.spec.mjs, detail-page-cards.spec.mjs                                           |

Keep static candidates separate from browser-confirmed defects. For example,
the standalone HomeDomainTiles example has its own tests and no production
caller. Changing it does not change the Discover page. Preserve that distinction
when measuring adoption.

### Checking a change

Run `npm run check:design` from `client/` in a Git checkout. This runs the
inventory and ownership tests, then checks the working tree including new files.
The comparison defaults to `HEAD`. Set `DESIGN_BASE` to an available revision to
review a branch, for example `DESIGN_BASE=origin/main npm run check:design` in Bash.
CI compares pull requests with their base commit and pushes with the previous
tip of main.

The report lists new candidates first and prints before and after counts by
owner and category. It compares individual occurrences by file, selector,
property, value and category. Moving an unchanged rule down a file is quiet.
Moving it to another component or adding a duplicate prompts review. A new
candidate can be an improvement, including replacing a local literal with a
token inside a deep selector. Check the context before changing it.

The following ownership rules apply across the current source, independently of
the comparison revision.

- A `TableOfContextTableSurface` already renders a table. Pass table sections to it.
- A `TableOfContextPage` within an existing page needs `embedded`. A dynamic binding
  needs browser verification. The UX gate also checks frame ownership across
  component boundaries on the Domain quality inventories.
- Choose a filter panel layout instead of targeting its body, heading, search
  or footer wrappers. Keep title and identity typography in
  `TableOfContextDetailCard`. Public field classes and slotted content remain
  available for feature-specific layout.

Prefer a shared variant. If a private style override is necessary, add one
entry per declaration to [design-exceptions.json](../../scripts/design-exceptions.json).
Copy the exact `file`, `selector`, `property` and `value` from the diagnostic.
Include the owning feature in `owner`, explain the user need in `reason` and
provide an existing client-relative `test` path under `src/` or `e2e/`. Review
the test for coverage of that exception. Remove the entry when the declaration
changes or disappears. The check rejects stale entries and missing evidence.
Structural errors must be fixed in the template.

Run `npm run test:ux-gate` for rendered behavior. Source checks cannot resolve
dynamic components, cross-file slot composition or computed contrast.
