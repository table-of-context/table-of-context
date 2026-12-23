# Critical Data Elements in shared search

Search for a Critical Data Element by its Business Term name, definition, justification or business impact. Open the CDE result to see its designation, owner and criticality. An enterprise designation shows **All domains**. You can also find designations without an owner.

Filter by Domain, Owner or lifecycle status. The Domain refers to the designation and can differ from the Term’s domain. Retired designations remain searchable for historical context. Archived Terms and records you cannot read are excluded from results and counts.

Use `entity_type=critical_data_element` with `/api/search` to limit results to CDEs. The response includes `counts.critical_data_elements`.

Search Results displays a CDE tab, Content type checkbox, grouped preview section
and paginated rows. Scope, a gem icon and readable lifecycle badges distinguish
CDEs from their underlying Terms. The selected tab is kept horizontally visible
on narrow displays without moving the page vertically. Discover's search scope,
URL navigation and autocomplete suggestions also support CDEs. Existing Tag results
still include only their five supported assignment types, with a zero CDE count.

![Search results filtered to Critical Data Elements](screenshots/search-cdes-filtered.png)
