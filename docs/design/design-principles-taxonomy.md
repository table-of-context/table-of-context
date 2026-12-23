# Design principles: Glossaries, Business Terms and taxonomy

Glossary browsing, Business Term editing and selection, relationships and taxonomy imports.

Read the [design philosophy](design.md) and [shared principles](design-principles.md) first. Shared typography, theme roles, accessibility and responsive rules apply throughout. Dimensions from original mockups describe proportions; use existing tokens and shared controls. Display only implemented, authorized capabilities and real API data.

## Glossary browsing

Glossary browsing uses a left filter panel with grouped checkbox facets, search, and clear-all action. The results area contains count/create action, term definitions, domain, owner, status, and update date. Alphabet navigation complements pagination below the table. Counts and facets must come from the actual query/model, not screenshot examples.

## Business Term pagination

- Use consistent caption-size page numbers in compact square controls, with centered content and small chevron icons for Previous and Next.
- Keep the active page, disabled states, accessible button labels and keyboard focus visible; local pagination styles must override generic button padding.

## Business Term editing and recovery

- Show eligible Glossaries once, in catalogue order. Check creation rights for each destination separately from edit rights. If the Glossary checks fail, show the error and disable submission without presenting a partial set of choices.
- If the Term itself fails to load, offer **Retry** to restart the editor request.
- When the author changes the destination of a new Term, reset publication status to Draft so the author can review it under the new Glossary's rules.
- When the same account signs back in, keep the draft, change reason and unsaved-change warning intact. Recheck permissions before allowing submission. If access has been revoked, prevent saving. Clear the previous account's draft when the account changes.

## Selecting a Term for Critical Data Element designation

Use the Term name as the primary label. Show the Glossary name when available
and the publication status as supporting text. If those details still leave
identical choices, add `Glossary #<id>` for different Glossaries or `Term #<id>`
within one Glossary. If Glossary names cannot load, keep the eligible Terms
selectable and use the same reference rules. Preserve those distinctions for
keyboard users and submit the selected Term's ID.

## Inline relationship management

- Business Terms, Business Objects and Business Attributes reuse the compact **Add comment** button style for **Add relationship**, including its outline, hover surface and visible keyboard focus. Row actions use the shared compact ellipsis menu.
- Vertically center relationship labels, related-concept metadata, state badges and actions within each table row.
- Separate outgoing and incoming cards preserve assertion direction, entity icons, state and contextual criticality. Incoming rows are read-only unless authored from their source with the required permissions. Narrow layouts become labelled row cards rather than requiring horizontal page scrolling.
- Relationship authoring uses the shared focus-trapped modal shell: definition and target search on the left, live preview and a Yes/No criticality fieldset on the right, stacked on narrow screens. Unsaved changes are guarded; publication actions and confirmation dialogs retain their standard control hierarchy.
- Criticality uses semantic danger/neutral badges with icons and visible text. It means target importance in the source context, never global CDE designation. Published criticality edits are replacement drafts; no unsupported Reason field is collected.

## Taxonomy import dialog

- Use a compact, approximately 768 px surface with a title, short subtitle, and icon-only close action.
- Present file selection as a keyboard-accessible Turtle dropzone, replacing it with a filename and remove action after selection.
- Use two responsive radio cards for validation-only and draft import. File selection continues to validate automatically. Successful validation with no errors switches the primary action to Import taxonomy and selects draft import; warnings do not block it. Only pressing Import taxonomy writes draft content to the database. Removing or replacing the file resets the action to validation.
- Keep errors and warnings distinct through text and icons, with restrained semantic tints and wrapping, secondary RDF/OWL resource names.
- Distinguish RDF syntax errors, mapping conflicts, and unsupported constructs in diagnostics, showing the source subject/predicate/object and suggested resolution. Never call a valid-but-unsupported statement invalid RDF.
- Expose an opt-in skip-archaic checkbox and explicit map/create-reference/skip controls for unresolved external classes. Changing resolutions invalidates import readiness until revalidated. Saved source mappings are displayed but not silently replaced.
- Preview full source IRIs, collision-resolved keys, property classification, and domain/range metadata. Datatype properties are schema metadata; `owl:Thing` subclass edges are omitted with a warning. Only an unchanged, resolved preview can be imported.
- Bound and independently scroll validation details. Keep the header and footer visible, with a body-scroll fallback on short viewports.
- Place status on the left and Cancel plus the mode-specific primary action on the right. Reuse the existing shared theme, spacing, typography, and control tokens.

## Related documentation

See [Glossaries](../glossaries.md), [Business Terms](../business-terms.md) and [taxonomy import](../taxonomy-import.md) for current behavior.
