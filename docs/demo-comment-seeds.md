# Demo threaded Comments

Open a discussion on a catalogue record. Follow the replies and check how the original author and later participants are identified.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](comments.md)

## Coverage and content

Baseline totals below exclude manually created discussions and include the two
retained deleted placeholders. Normal API comment counts exclude deleted rows.

| Entity type | Total entities | With discussions | Without discussions | Without (%) | Comments | Roots | Replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Data Products | 15 | 6 | 9 | 60% | 27 | 8 | 19 |
| Use Cases | 40 | 14 | 26 | 65% | 34 | 15 | 19 |
| Business Terms | 200 | 50 | 150 | 75% | 80 | 50 | 30 |
| Data Assets | 353 | 75 | 278 | 78.8% | 100 | 75 | 25 |
| Total | 608 | 145 | 463 | 76.2% | 241 | 148 | 93 |

Products discuss customer identifier joins, marketing permission, ledger cut-offs,
risk context, pension privacy and claims reconciliation. Use Cases discuss actual
input dependencies, success criteria and intended decisions. Fifty named Business
Terms distinguish related concepts in their seeded glossary. Asset discussions
cover five declared tables and their seventy columns, using actual qualified paths,
column types and nullable contracts. Most discussions are short; selected Products
and Use Cases contain four-person threads with three reply levels.

Eighteen comments (7.5%) have one previous-body revision and row version 2. Two
parents (0.8%) are soft-deleted: obsolete Customer Profile onboarding guidance and
an incorrect assumption about country filing reviews. Each retains a corrective
reply. Public Comments projections and HTTP responses mask their stored content.

## Participants and authority

Use the discussion history to distinguish the person who wrote a comment from a moderator. Deleted entries can remain as placeholders so readers can still follow replies.
