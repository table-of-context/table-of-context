# Design principles: Discovery and search

Discover hero, search scopes, discovery toolbars, landing hierarchy and supporting panels.

Read the [design philosophy](design.md) and [shared principles](design-principles.md) first. Shared typography, theme roles, accessibility and responsive rules apply throughout. Dimensions from original mockups describe proportions; use existing tokens and shared controls. Display only implemented, authorized capabilities and real API data.

## Discover and search

The [Welcome reference](welcome.png) places the subject on the right and leaves
space for copy on the left. In **Discover**,
the default bundled image uses `90% auto` at `100% 70%` above 768px. At 768px
and below it uses `cover` at `65% 50%`. Respect uploaded artwork and a custom
focal point. Keep the hero height content-driven and use the theme's overlay
to maintain contrast.

Search is the main action. Keep the selected category when requesting suggestions
and submitting a search. Arrow keys move through suggestions, Escape closes the
list and Enter opens the highlighted item. With no highlighted item, Enter
submits the query. Returning from a suggestion restores the query and category.

Search and Tag results share an 8px gap from the bottom of the full title to
the description. Let long titles wrap before measuring the gap.

## Discover hero and global search

### Hero content

Recommended structure:

1. Shared integrated Home breadcrumb, aligned with catalogue-page breadcrumbs
2. Clear H1 focused on user value
3. One-sentence supporting message
4. Main search field
5. Search-scope chips

Use the configured headline and introduction. The defaults are
**Discover trusted data** and “Find and reuse governed data products across your organization.”

### Search field

- Give the input an accessible label independent of its placeholder.
- Use `--landing-search-height` for the control's responsive minimum (46–52px) and `--landing-search-radius` for its corners. The input and Search button use `--font-size-small`.
- Use the landing surface, border and text roles in both themes. The Search button uses `--landing-action`.
- Keep the scope selector beside the Search button where space permits.
- Keep its corners rounded like the adjacent Search action, including hover, focus and open states.
- The scope dropdown fits full category labels within the viewport without resizing its search-bar trigger.

### Focus state

- Workspace search and controls use the existing `--focus-ring` and `--focus-ring-soft` aliases for visible keyboard focus.
- Discover retains its existing branded search focus treatment. Do not apply a global green or navy override to the landing search.

### Search-scope chips

- Minimum height: `32 px`
- Horizontal padding: `12 px`
- Gap: `8 px`
- Radius: pill
- Use existing Discover chip surface, hover, selection and text tokens in both themes.

## Landing page hierarchy

Discover retains its composition within the shared `--layout-container-wide`
(1680px) cap and `--app-page-padding` gutters, aligning hero and body content
with other pages. On desktop, limit the search form to the smaller of 72% of
the available width and `--landing-search-max-width`. At 768px and below it
can use the full width.

On desktop, compact Start exploring cards and a populated Recent activity panel
share a bottom edge. Empty activity panels and stacked tablet and mobile layouts
retain their natural content height.

1. Global navigation
2. Hero and search
3. Search-scope filters
4. Featured introduction with a link to Data Products
5. **Start exploring** links to Data Products, Data Domains, Glossaries and Use Cases
6. Supporting rail with the purpose panel and Recent activity

## Discovery supporting panels

### Purpose panel

Use a soft green feature panel to explain the purpose or benefit of the catalog.

- Background and optional border: existing theme-aware guidance-panel roles
- Radius: `12 px`
- Padding: `24 px`
- Heading and body: shared typography roles for the panel's purpose and density

### Recent activity

- Themed surface with subtle border
- List items separated by spacing or light dividers
- Activity icon: `36 to 40 px` circular background
- Item title: `14 px`, weight 600
- Supporting text: `12 to 14 px`, muted
- Provide View all only when a complete activity page exists

### Rules

- The right rail should support, not compete with, discovery.
- The purpose dialog's Browse domains action opens Data domains (`#domains`).
  Former `#catalogue-domains` bookmarks open that same live catalogue; the separate
  sample-based Explore by domain page is removed.
- Recent activity shows up to six of the signed-in user's newest accessible activities.
- Avoid more than two stacked panels on the landing page.
- On smaller screens, move the rail below the main content.

## Search-scope availability

- Discover category shortcuts stay on one non-scrolling row. Hide whole chips that do not fit, restore them when space becomes available, and keep every category available in the Search scope dropdown.

## Shared discovery toolbar

- Data Products and Use Cases share the same filter bar, compact search and `FilterDropdown` controls. Page-level configuration supplies the filter labels, icons, options and selected values.
- Dropdown selections are drafts until Apply; Clear clears the draft. Escape or clicking outside cancels uncommitted changes. One dropdown opens at a time.
- Clear all resets search and every filter, but retains sorting. It is disabled when no search or filters are selected.
- On small screens search takes a full row and filter controls wrap below it. Shared styles use existing theme tokens in light and dark modes.

Search results reuse the compact Domain tree inline in the existing filter rail.
Parent and subdomain counts come directly from the current search response, not
catalogue totals or summed descendants. Ancestors missing from the bounded facets
are disabled structural paths without invented counts. Search retains independent
multi-selection of exact Domain IDs and immediate filtering; disclosure and local
Domain-name search never submit a new catalogue query.

## Related documentation

See [search and discovery](../search-and-discovery.md) for current search behavior and supported capabilities.
