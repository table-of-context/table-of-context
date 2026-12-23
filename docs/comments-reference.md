# Comments API and permissions

See [Comments](comments.md) to start or moderate a discussion.

## Read and update a discussion

Open the first page of top-level comments, then request the replies for a specific parent. Top-level comments appear newest first and replies oldest first. Deleted parents remain as placeholders so you can follow the conversation. The active count excludes deleted comments.

Use the current version when editing or moderating. After a conflict, refresh the comment and review its latest text before retrying. Editing records the previous wording. Moderation hides the body and keeps the reason private.

## Browser API and authorization

The authenticated `/comments` router receives the normal `/api/comments` alias.
All reusable services check enabled human identity and target visibility before
counts, reads or mutations. This preserves private Glossary/Business Term 404
semantics and protects direct Comment-ID requests. The supported operations are:

| Method | Path                                   | Behavior                                                                            |
| ------ | -------------------------------------- | ----------------------------------------------------------------------------------- |
| GET    | `/comments/entities/{type}/{id}`       | Roots, newest first; offset/limit (default 10, maximum 100)                         |
| POST   | `/comments/entities/{type}/{id}`       | Create a root or reply; author comes only from the session                          |
| GET    | `/comments/entities/{type}/{id}/count` | Authorized active count across all depths                                           |
| GET    | `/comments/{id}/replies`               | Immediate replies, oldest first, paginated; deleted parents remain readable         |
| GET    | `/comments/{id}`                       | Refresh a masked saved version after a conflict                                     |
| PATCH  | `/comments/{id}`                       | Author-only body edit, mandatory If-Match, immutable snapshot in the transaction    |
| DELETE | `/comments/{id}`                       | Scoped moderation, mandatory If-Match, optional private reason; returns placeholder |

Roots are the only automatically loaded page. Responses include safe author names,
body or NULL, timestamps, edited state, row_version, immediate reply counts and
server-computed can_edit/can_reply/can_delete actions. A page also supplies checked
viewer identity/name, can_post, root total and active comment_count. This avoids
fetching the current User independently for every Comments section. Snapshot bodies
and moderation reasons never appear in public responses.

An enabled person who can read the record may comment. Only the original author may edit an active comment. Moderators can remove a comment within their authority but cannot rewrite someone else’s words.

Moderation can remain available on archived Terms and retired CDEs. Enterprise CDEs require administrator authority. Ownership of a related Asset does not confer moderation rights.

| Authority                                            | Moderation scope                                                                                                |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Administrator                                        | Existing global administrative scope                                                                            |
| Data Domain Owner / Lead Data Steward / Data Steward | Exact authorized Data Domain; Business Terms resolve through their Glossary, Assets through their Source System |
| Data Custodian                                       | Data Assets whose Source System is in an assigned Application Domain or its descendants                         |
| Other reader / author alone                          | No deletion authority                                                                                           |

Existing Data Domain responsibilities do not inherit to child Data Domains.
Application Domain custody does inherit downwards. Shared Source Systems and NULL
Application Domain associations do not themselves grant custody. A valid separate
Source System Data Domain responsibility can independently grant moderation.
General Asset metadata edit permissions are not widened.

Creation locks the target, validates same-target parent membership, rejects a
deleted direct parent and checks the ancestor chain iteratively for corruption or
cycles. New children cannot move existing comments. Editing and moderation use the
same target-first lock order before checking versions. Body and identity update
schemas reject author/target/parent injection. Target existence and permissions are
rechecked server-side regardless of displayed controls.

## Audit and retention

Audit receipts identify the comment, its parent and the people involved. They exclude comment bodies, previous wording and private moderation reasons.

Moderation preserves discussion history. Suspending an author keeps earlier attribution intact. Coordinate any permanent erasure with the person responsible for retention and backups.
