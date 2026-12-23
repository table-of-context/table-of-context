# Demo Critical Data Elements

Compare an enterprise Critical Data Element with a domain-specific one. Check which steward can maintain each definition and which Assets represent it.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](critical-data-elements-ui.md)

## Enterprise authority

The complete reference CLI now creates the independent bootstrap Administrator
John Doe before the reference catalogue and reuses `john.doe` for all **80** CDE
examples by default. `--cde-administrator-username` may select another existing,
enabled Administrator. The 108 governance reference users retain their Guest roles.

The standalone CDE command does not bootstrap accounts. Without an explicit
`--administrator-username` it creates **72 domain CDEs** and reports eight
enterprise examples unavailable. A supplied Administrator is used only for
enterprise creation/approval; its identity and role are never changed.

- Do not promote a seeded Guest account: the reference seed intentionally refuses
  conflicting account-wide roles on rerun. Use an independently established operator
  administrator, or retain the strict source-users-only/domain-only mode.

## Dataset

| Scope | Count |
| --- | ---: |
| Customer | 4 |
| Finance | 4 |
| Human Resources | 4 |
| Information Technology | 4 |
| Reinsurance | 4 |
| Risk | 4 |
| Banking | 4 |
| Life & Pensions | 4 |
| Non-Life | 4 |
| International | 4 |
| Each of Belgium, Czechia, Greece, Hungary, Poland, Romania, Slovakia and Spain | 4 |
| Enterprise (administrator supplied) | 8 |
| Total with enterprise prerequisite | 80 |

Enterprise examples: Customer Identifier, Financial Transaction, Solvency Ratio,
Legal Entity, Risk Appetite, Application, Worker and Account Holder. Only Customer
Identifier and Legal Entity also have domain designations. The full plan covers
78 distinct Terms, leaving **282/360 (78.3%)** without any CDE. Domain-only mode covers
72 Terms, leaving **288/360 (80%)** undesignated. No Terms, Domains or Users are added
to reach a numerical target.

| Attribute | Full plan (80) | Domain-only (72) |
| --- | ---: | ---: |
| CRITICAL | 20 | 18 |
| HIGH | 40 | 36 |
| MEDIUM | 20 | 18 |
| APPROVED | 58 | 52 |
| PROPOSED | 18 | 16 |
| RETIRED | 4 | 4 |

The 18 existing Domain Owners are accountable for their own domain's records and
relevant enterprise concepts. Four different existing lead/steward participants per
domain supply **72 distinct stewards**. Domain leads perform domain decisions under
the actual publication policy; enterprise decisions require the explicitly supplied
administrator. Responsibility changes or disabled participants fail clearly before
CDE writes rather than granting additional rights.

Each designation has its own business reasoning and impact. Retired examples describe
previously prioritized controls while preserving their historical approval.
Review due dates depend on the date you open the catalogue.
