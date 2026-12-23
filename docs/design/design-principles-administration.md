# Design principles: Administration

External Agent permission selection and External Application credential management.

Read the [design philosophy](design.md) and [shared principles](design-principles.md) first. Shared typography, theme roles, accessibility and responsive rules apply throughout. Dimensions from original mockups describe proportions; use existing tokens and shared controls. Display only implemented, authorized capabilities and real API data.

## External Agent MCP permission selector

The approved [external-agent permission mockup](mcp-permissions-reference.jpg) governs Settings → External agents. The existing Settings header, administration navigation, domain/role controls and agent identity remain. Editing an existing agent focuses its configuration; name and description remain available through an identity disclosure. The editor uses the available viewport and keeps its save/cancel footer visible. Inventory, token connection guidance and audit details return when editing finishes. No other Settings section adopts this layout.

Keep permission selections when the administrator searches or changes filters. Show a confirmation before applying a bulk change and display the result in the dialog.

### Catalog and security presentation

Group tools by the work they support. Show the operation, scope, restrictions, prerequisites and required roles for each permission.

Every current registered operation is represented. One operation can require separately selectable action grants: request preparation and submission remain independent. Ingestion and the two existing maturity prerequisite capabilities are labeled separately from MCP operations. Human-only or unsupported tools are reference-only and cannot be granted by displaying them. The header counts selected permissions against the selectable catalog; category/filter counts include the visible catalog population, including unavailable reference entries. An information caption explains this distinction. Never hardcode screenshot counts.

Catalog counts come from the API, never a fixed screenshot or a historical registry inventory.

Group unfamiliar categories under **Other tools**. Keep saved permissions visible for review or removal when a tool is unavailable.

### Interaction

- Compact rows contain a checkbox, readable label, type/scope badges and an independently operable information button. Long names retain their full label in details. Descriptions are absent from ordinary rows. Desktop rows use the existing 46px control-height token; badges use the existing badge typography token.
- Search is immediate and case-insensitive across label, technical identifier, description, category, scope and supplied restrictions/permissions. It makes no per-keystroke request and preserves input focus. Enter in search does not submit the agent form. All/Enabled/Disabled filters combine with category/search without changing the draft. Clear filters restores the full view, not default permissions.
- All tools groups rows under their category headings. Each category checkbox has checked/unchecked/indeterminate state and applies to all selectable permissions in that category, including those hidden by filters. Its label explains that scope. Other categories are untouched. There is no unrestricted global enable-all control.
- Bulk additions containing actions, prerequisite capabilities or unclassified entries require an explicit shared confirmation listing the affected grants and action count. Declining leaves both the draft and category checkbox unchanged. Individual checking is already an explicit selection. No grant takes effect before saving the configuration.
- Details use an expandable panel in the tool workspace, preserving the list's state. It shows the technical ID, authoritative description, type, scope, restrictions and supplied requirements. Long details scroll within the workspace. Opening details does not select a tool. Escape/close returns focus to its information button; Escape is contained so it does not accidentally cancel Settings.
- Review shows the current draft grouped by category, highlighting actions, broad scopes, capabilities and unknown/unavailable selections. It does not save. Return preserves filters and selections.

### Persistence and responsive layout

Stable agent registration receives the unchanged name, description, domain, role, enabled flag and exact selected identifiers, independently of credential generation. The legacy token configuration endpoint remains compatible. The backend retains default deny, explicit tool/action grants, domain/role enforcement, mutation approval rules and audit behavior. Additional analytical prerequisite grants remain separate from individual tools. The backend accepts the complete supported catalogue; unknown catalogue additions are never automatically selected.

Saving disables grant changes and prevents duplicate submissions. A failed request retains the complete draft and displays the existing error feedback. Success refreshes the inventory and marks the draft clean. Cancel, Settings close, section navigation and reload use the shared unsaved-change protection. Cancel does not write; reopening restores saved grants. Search/category/status changes are view changes and do not trigger discard protection.

On desktop the tool categories occupy a compact left rail and the tool list scrolls independently in a bounded workspace; search, summary and the editor footer remain visible. Details and review share that space. The approval mockup is followed for hierarchy, density, category rail, rows, badges, orange active accents, borders and footer positioning. Existing theme tokens take precedence over sampled photograph colors. At narrow widths categories become an `AppSelect`, badges wrap into a secondary row and the editor uses normal vertical scrolling rather than clipping configuration controls. The existing mobile administration navigation is retained. No page-wide horizontal overflow is intended.

## External Applications in Settings

External agents also register identity before issuing credentials. Retain the approved
MCP selector hierarchy and responsive behavior; business-area headings and Read/Write/Publish
badges come from backend metadata. Show missing prerequisites and required roles without
changing saved selections. Link permission details to the generated MCP developer reference,
whose schemas and caller/access facts come from the live backend registry. Credential lifetime
controls, confirmation, one-time secrets and audit activity remain separate from access editing.

Keep External agents and External apps as separate administration navigation
entries and overview shortcuts. Use External apps for the application panel heading
and left-align navigation labels, including when a label wraps. Applications reuse the existing Settings shell,
credential cards, field spacing, typography, confirmation groups, status badges and
one-time secret and copy controls.

Application registration is separate from token generation: name, description,
required accountable Data Domain and enabled state establish a stable identity.
Present independently selected catalogue capabilities in a compact business-area
matrix, driven by the server's permission catalogue. Keep read, write and publication
actions separate according to that catalogue. New applications start with no API
permissions; explicit presets never pick up future grants automatically. Keep
per-source Manual Asset grants separate, and preserve them when the catalogue
selection is saved or cleared. Explain exact-domain scope and human ownership
requirements through the affected API details dialog. Applications have no
domain-role or MCP permission picker. The inventory shows registration status, domain and each token's
prefix, expiry and active/disabled/expired/revoked state. Generation and expiry use
the existing temporary/permanent lifetime controls; generation and rotation reveal
the secret once in component memory. Never persist it in browser storage. Preserve
selectable text and manual-copy guidance when clipboard access fails.

Native required fields and server errors preserve input; pending requests disable
submission and Settings navigation. The shared unsaved-changes guard protects
application edits, token lifetime drafts, Settings close and section navigation.
Rotate, revoke, expire and delete use the existing inline confirmation pattern.
Application deletion revokes every token while retaining immutable publisher
attribution. Leaving the panel discards a displayed secret. At narrow widths retain
the established stacked Settings navigation and single-column fields, with wrapping
lifecycle actions and internal scrolling. Audit displays **External application**
as a separate actor kind and never calls its identity a User or External agent.

## Related documentation

See [External Applications](../external-applications.md) and [MCP](../mcp.md) for current identity, authorization and tool contracts.
