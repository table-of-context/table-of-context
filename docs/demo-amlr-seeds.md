# Synthetic AMLR example

Compare international definitions with country-specific obligations. This fictional example illustrates traceability and does not establish regulatory compliance.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](business-rules.md)

## Portfolio and governance

The portfolio contains 14 Objects and
40 Attributes. One public `AMLR` Collection belongs to the existing Customer
Data Domain and its Lead Data Steward. All authoritative concepts are native,
published records with immutable seed-key and source-provenance Properties.

The eight existing country Data Domains are reused. Dedicated marked
`<Country> AMLR Adoption` Collections keep this deliberately mixed-coverage
portfolio separate from the existing complete Business Models. They are owned
by their respective enabled Lead Data Stewards.

| Country | References | Local definitions | Complete | Logical only | Adoption only |
| --- | ---: | ---: | ---: | ---: | ---: |
| Belgium | 11 | 7 NL | 7 | 3 | 1 |
| Czechia | 10 | 5 CS | 7 | 2 | 1 |
| Greece | 10 | 5 EL | 5 | 2 | 3 |
| Hungary | 10 | 4 HU | 7 | 2 | 1 |
| Poland | 10 | 7 PL | 7 | 2 | 1 |
| Romania | 10 | 6 RO | 7 | 2 | 1 |
| Slovakia | 10 | 5 SK | 5 | 2 | 3 |
| Spain | 12 | 7 ES | 10 | 1 | 1 |
| **Total** | **83** | **46** | **55** | **16** | **12** |

Coverage is approximately 66% complete, 19% logical-only and 14% adoption-only.
There are 37 references without a local definition, including both Objects and
the PEP Indicator in every country. These inherit the original definition.

Every reference points directly to a native Object or Attribute of the same kind.
Local definitions belong only to the adoption record. They do not update the
original or siblings. Local semantic relationships use local reference IDs and
are published through the normal content-free context-review lifecycle.

## Source curation

The English definitions describe customer due diligence at a fictional insurer.
The 46 localized demo definitions
illustrate how country teams can adapt common concepts. Seeded Business Terms
record a demo provenance label or a public supervisory reference.

- The portfolio covers identity, beneficial ownership, representation, economic
  activity, funds, and beneficiaries. Examples illustrate how an insurer might
  organise these data and do not establish compliance obligations.
- The PEP Indicator covers the recorded status of politically exposed persons, their
  family members, and close associates. The FIU request indicator illustrates an
  individual contribution to an aggregate supervisory datapoint.
- The Spanish examples retain DNI/NIE, CIF, CNAE, and surname context. Belgium has
  Dutch examples, and the Belgian KBO and Czech ICO identifiers remain illustrative.
