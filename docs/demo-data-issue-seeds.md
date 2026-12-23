# Data Issue lifecycle

Compare an open Issue with a resolved one. Check the responsible person, changes in status and the evidence recorded for each decision.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](my-tasks.md)

## Lifecycle content

NEW records contain reporting information, but no confirmed owner, actions,
target date or plan. TRIAGE records contain refined scope, observed and expected
outcomes and classification, without pretending planning has finished.
Ownership is confirmed during Planning, not intake.

The planning form also offers **Generate actions with AI** next to manual action
creation. This is separate from demo seeding and runs only on request. It returns
2–4 distinct, editable action titles, replacing unsaved drafts (including the
starter examples) while retaining saved actions. Each suggestion includes an
optional eligible owner and an estimated working-day target. Owners and dates
remain editable; nothing is persisted until the planner saves the plan.

The authenticated `POST /data-issues/{issue_id}/suggest-actions` endpoint accepts
only `expected_version` and checks current visibility, planning authority and
Triage/Planned status. It uses the configured generation provider and the existing
expensive-request throttle. Its response contains 2–4 action objects with
`title`, nullable `assigned_to_id` and locally resolved `assigned_to_name`,
`estimated_working_days`, and `target_date` (an ISO calendar date).
Unavailable providers, invalid output and stale versions return explicit errors
without replacing the current drafts.

The provider receives up to 20 eligible owner ID/role options from the governing
Data Domain responsibility roster, ordered by ID/role rather than by person name.
Roles are limited to Steward, Lead Data Steward and Data Domain Owner. Returned
IDs must match offered options; an empty roster permits only unassigned actions.
These roles support investigation, coordination and governance suggestions but
do not imply technical implementation skills. The server resolves display names
after generation; they are never part of the provider prompt.

Scheduling uses today's server UTC date and an integer estimate of 1–365 working
days from that date for each action, independently. Table of Context computes target
dates by advancing beyond today over Monday–Friday; weekends are skipped, public
holidays are not. Estimates do not represent commitments, actual availability,
or an automatically sequenced plan.

**Privacy boundary:** the outbound request is constructed server-side from an
allowlist of validated issue category, applicable quality dimension or
non-quality subtype, primary subject type, offered owner IDs with controlled
roles, and today's UTC date. Domain names/descriptions, issue
titles and narratives, observed/expected values, impact, root cause, remediation
approach, planning notes, dependencies, existing action text, evidence/files/URLs,
catalogue names, SQL/check definitions, people/team names, issue/catalogue IDs
and existing plan dates are never sent by this action-suggestion workflow.
No free-text summarization or heuristic
redaction is used. Suggestions are deliberately general because the provider
does not receive the actual concern or records. This boundary does not change or
certify the separate intake context-drafting or other existing AI workflows.

Forty issues have agreed plans and issue-specific actions: 2–4 initial actions
per issue, plus one additional action following a failed review. There are
**121 actions** in a fresh cohort. IN_PROGRESS records mix completed, underway,
open and blocked work, including scope corrections and revised accountability.

Eight VERIFICATION records have completed actions and acceptance context but
no final Resolution summary or Resolved at/by. This historical import does not
call the legacy submission command, whose handoff-summary requirement is
unchanged. The current verification-completion form accepts an explicit final
summary when the verifier records Passed.

Ten CLOSED records have Passed verification, a method, concrete review notes,
an implemented correction distinct from the proposed approach, and real
verifier/closure User references. Existing `closed_at` and `closed_by` storage
provides the UI's Resolved at/by; no duplicate resolution fields are added.
One issue failed its first review, returned to remediation, gained an archive
repair action, and passed its second review.

Discussion is stored as **133 real Data Issue comments**, with distinct reporting,
scope-review, remediation and verification updates. Evidence uses notes and real
Term revisions or retained DQ results; there are no fake uploaded files or URLs.
Real quality observations are never rewritten to manufacture a successful check.
