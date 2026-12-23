# Data Quality consistency and Data Issue versions

## Consistent quality state and issue history

Quality evidence, assessment and issue history have separate purposes.
Evidence records observations. An assessment summarizes the current governed
state. An Issue version preserves the state reviewed at a particular point
in its lifecycle.

## What changes an assessment or Issue?

An assessment reflects the quality results available for the Asset. A later result can change the current score without changing the evidence attached to an earlier Issue version. When investigating a discrepancy, compare the assessment date and the underlying results.

Editing the Issue can create a new revision even when its lifecycle status stays the same. Comments remain in the discussion history. Compare each version with its predecessor to understand what changed. Reopening an Issue can make decisions from a previous visit to a later stage obsolete.

## Correcting an assessment

Run a dry run for the affected Assets first. A correction adds a new audited assessment when evidence or calculated values differ. Existing history stays intact.

### Explicit reconciliation runbook

Run from `server/`, with the normal environment pointing at the intended
database. First review the dry-run JSON for explicitly named Assets:

```bash
uv run python -m scripts.reconcile_quality_assessments --asset-id 123 --asset-id 456
```

Only after reviewing the differences, apply that bounded batch:

```bash
uv run python -m scripts.reconcile_quality_assessments --asset-id 123 --asset-id 456 --apply
```

For a catalogue review, use an ordered batch and resume using the returned
`next_after_id`, not an offset:

```bash
uv run python -m scripts.reconcile_quality_assessments --after-id 0 --limit 100
uv run python -m scripts.reconcile_quality_assessments --after-id 100 --limit 100
```

The second command is illustrative: substitute the actual cursor from the first
report. Each invocation uses a fresh transaction; batch sizes are 1–500.
Dry-run acquires the same locks as apply, but rolls back and persists nothing.
Apply commits replacements and their `internal-maintenance` audit receipts
together. Missing Assets fail explicitly. Score and coverage values in reports
are decimal strings, preserving exact values and audit metadata compatibility.
Repeated apply with identical evidence is a no-op. Both modes can briefly block
concurrent writers to the same Assets; schedule small batches accordingly.

Preserve the revision history and evidence when rolling back an installation. Older Issues may have only a starting snapshot.

### Version triggers and compatibility

The full issue snapshot is the shared source for meaningful-change detection:
description, ownership, severity/priority, lifecycle state, plan dates and text,
ordered subjects, remediation actions, evidence and links are business state.
Creation/update timestamps, concurrency tokens, revision pointers and external
sync metadata are excluded recursively. Surrounding whitespace and absent/empty
text are equivalent. Semantic changes to nested actions or evidence do create
versions; identical submissions do not. Existing action completion instants and
unchanged planning calendar dates are preserved rather than rewritten.

The first automated failure snapshot pins the exact immutable result that
triggered the issue. Repeat/passing observations may remain timeline activity
without a new business revision. Discussion remains separate activity. No
mutable assessment payload is embedded into issue history.

If another person saves a change first, the API returns 409. Reload and compare the latest version before trying again.
