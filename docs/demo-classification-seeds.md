# Demo confidentiality assignments

Select a column and compare its direct confidentiality label with the effective label. Follow the explanation to the source of the higher classification.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](classifications.md)

## Inheritance demonstrations and source limitations

The existing engine resolves all effective values; the seed stores only direct
assignments.
See [the classification inheritance model](classifications.md) for the full
five-rule contract, publication boundaries and explanation semantics.

* **Table → columns:** customer columns inherit table labels; five selected identity
  fields demonstrate a higher direct decision.
* **Product → Assets:** Confidential Customer Profile and other Products propagate
  through their existing Asset memberships, even when an Asset is directly Internal.
* **Tag → Asset / CDE / Product:** Personal Data, Sensitive Data and Reference Data
  reuse existing links; Tag → Product → Assets demonstrates transitive propagation.
  Multiple table, Product and Tag origins combine by highest rank.
* **Database → tables/columns is unavailable in the source seeds.** Their root is an
  Asset of type `catalog`, followed by `schema`, not `database`. Namespace transparency
  does not make a catalog a database-classification origin. No database is manufactured
  and the existing engine is not changed.
* **CDE → Term → Assets (including Tag → CDE → Assets) is unavailable until a genuine
  semantic association is published independently.** Existing Product-Term seed links
  are explicitly draft. The resolver correctly requires published mappings and a
  published Product. This seed never approves/publishes links merely for a demo.
