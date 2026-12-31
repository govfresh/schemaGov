# Fees profile plan

**Status:** all three steps done on 2026-12-31.
**Replaces:** the "schemaGov organization updates" draft, whose work is already merged.

## Goal

Let a government publish its fees as data: what each fee is for, how much it costs, what law sets
it, which organization runs it, and when each price applies. Services and permits then point at
the fee instead of repeating it.

## Review of the earlier draft

The draft asked for organization work first, then fees. The organization work is done. See
"Organization structure refinement" in `ROADMAP.md`.

| Draft item | State |
|---|---|
| Organization type | Done as `organizationClassification`. Do not add `organizationType`. |
| `program` as an organization type | Rejected. `gs:Program` is its own entity. |
| Hierarchy by `parentOrganization` | Done. The validator rejects cycles and places used as parents. |
| Jurisdiction kept apart from organization | Done. SPEC 1.1. |
| ID guidance | Done. SPEC 2 and `profiles/org/README.md`. |
| `gs:OrganizationRelationship` | Reviewed and rejected. Existing terms cover most cases. |
| Multi-level example government | Done in `examples/example-gov`. |
| `FeeSchedule`, `Fee`, `FeeAmount` | Not started. This plan, with changes below. |

Three parts of the draft's fee chain change:

1. **No `FeeAmount`.** schema.org already has `UnitPriceSpecification`, with price, currency, unit,
   range and dates. SPEC 1.3 says not to mint what schema.org covers.
2. **A fee does not link to a permit.** `GovernmentPermit` here is one permit given to one
   applicant, not a kind of permit. The kind is a service, such as "Apply for a building permit".
3. **Links point to the fee, not from it.** A service or permit names its fee. Keeping one
   direction avoids two lists that disagree, the same reason `parentOrganization` is canonical.

## Paper test: what real schedules need

Sources, current as of 2026-12-31: San Ramon, Richmond, Oakland, San Rafael (building fees page only) and
Mendocino County in California, and Salt Lake City in Utah. The four PDFs were read in part. Every
Salt Lake City row was sorted by price pattern, about 1,500 in all, and most of the unusual ones were read.

Fifteen fees were mapped by hand to the model and passed a draft schema. Nine harder ones were then
worked out in dollars. The first version of the rules could not split an amount into parts with
different rates. The rules below can.

| Found in the schedules | Example | Effect on the plan |
|---|---|---|
| Base plus a rate | San Ramon building permit: $831, plus $34 per $1,000 or fraction above $25,000 | Was left to free text. Now structured. |
| A percentage of another fee | San Ramon plan check: 55% of the building permit fee | New: `percentage`, `percentageOf` |
| A deposit against actual cost | San Ramon development plan: $5,500 deposit, then staff time | New: `chargeBasis` |
| A refundable deposit | Mendocino trap deposit: $95 | New: `chargeBasis` |
| Set by another body | Mendocino mental health rates, San Ramon "Set by State" | New: `chargeBasis`. A price is not required. |
| Minimum or cap | Oakland inspections: at least $335.81. Mendocino SB2 fee: $75, up to $225 | `minPrice` or `maxPrice` beside `price` |
| Tiers by count or size | Mendocino apiary: 1-9, 10-50, 51 or more colonies | `eligibleQuantity` |
| Future prices already adopted | Mendocino dispatch: three years, three prices | Dated prices work as planned |
| A law cited for each fee | Mendocino: "GC 27361". Salt Lake City cites its code on about 1,300 of 1,500 rows. | `citation` as text, when there is no `Legislation` record to point at |
| One adopted edition a year | Oakland lists 12, Richmond 9 | A `FeeSchedule` is one edition |
| A living schedule, changed mid-year | Salt Lake City: one schedule since 2011, last amended 2026-11-23 | A `FeeSchedule` can also be a living document |
| A different rate on each part of an amount | Salt Lake City engineering review: 5% of the first $100,000, 2% above it | Each part states its own range |
| An amount included in the base | Salt Lake City survey: $290 for 100 feet, then $3.50 a foot | Same |
| A multiple of another fee | San Rafael investigation: three times the permit fee | `percentage` 300 |
| Old and new prices side by side | Salt Lake City business licenses: before and from September 2026 | Dated prices work as planned |
| Section headings | "Clerk Fees: Marriage License" | `category` as text |
| Fines and penalties | Richmond late tool returns, San Ramon violations | Included. See "Out of scope". |

These go in `description` as text. They are real but rare, or have no clean schema.org term:

- Seasonal prices, such as April to November
- Prices tied to an outside index, such as a tow surcharge based on fuel prices
- Percentage ranges, such as 0.5% to 1%
- Partial refunds, and whether tax is included
- "See also" notes about other fees that may apply

England's planning application fees (GOV.UK, Open Government Licence v3.0) fit, with one change:
"£15,433 plus £186 for each 0.1 hectare over 2.5, up to £202,500" needs a cap on the whole price. A
cap or minimum can now sit beside `priceComponent`. Every field of the HSDS `cost_option` table and
the CPSV-AP `Cost` class has a place in the model. See `crosswalks/hsds.md` and `cpsv-ap.md`.

Not tested: Piedmont, whose page holds no schedule link in its HTML, and San Rafael's ten other fee
pages.

San Rafael also prints a cost recovery rate for each fee, such as 17% for a board of appeals
hearing. Only one publisher does this so far, so it waits for a second.

## What exists today

| Term | Today | Decision |
|---|---|---|
| `gs:fee` on a permit | The amount charged, as `MonetaryAmount`. Used by all 60 Chicago pilot permits. | Keep it. Reword it as "the amount charged for this permit". This closes the `gs:fee` item in `ROADMAP.md`. |
| `cost` on a service | `free`, one `amount`, `description`, `waiverAvailable`. | Keep it for simple cases. It can also point at a fee. |
| `administeredBy` | Used on elections, funds and programs. | Reuse on fees. |
| `relatedLegislation` | Used on permits and services. The vocabulary lists permits only. | Reuse. List services, fees and fee schedules too. |
| `category` | Mapped to alert categories. | Remap it to `schema:category` inside `Fee` only, the way `status` already works on projects. |
| `citation` | Used in the `code` profile. | Reuse on fees, as text. |

## Model

```
FeeSchedule ── relatedLegislation ──→ Legislation
     ▲
     │ isPartOf
     │
    Fee ── administeredBy ──→ GovernmentOrganization
     │ └── priceSpecification: one or more prices
     ▲
     │ scheduledFee
     ├── GovernmentService.cost
     └── GovernmentPermit   (its own `fee` stays the amount charged)
```

New terms:

- `gs:Fee`, a subclass of `schema:Intangible`
- `gs:FeeSchedule`, a subclass of `schema:CreativeWork`
- `gs:scheduledFee`, from a service's cost or a permit to one or more fees
- `gs:percentage`, a number where 55 means 55%
- `gs:percentageOf`, the fee or fees the percentage is taken from
- `gs:chargeBasis`, with a code list: `fixed`, `actualCost`, `depositAgainstCost`,
  `refundableDeposit`, `setElsewhere`. Absent means `fixed`.

### Fee

| Property | Required | Notes |
|---|---|---|
| `@id`, `@type`, `name` | Yes | The `@id` stays the same when the price changes. The name must make sense alone: "Impound fee, second offense", not "2nd offense". |
| `administeredBy` | Yes | The organization that runs the fee. |
| `priceSpecification` | Yes | One or more prices. See below. |
| `isPartOf` | No | The `FeeSchedule` editions that include it. A list. |
| `category` | No | The publisher's section heading, as text. |
| `citation` | No | The law as printed, such as "GC 27361". |
| `relatedLegislation` | No | The law that sets this fee, if it differs from the schedule's. |
| `description`, `url`, `identifier` | No | A local fee code goes in `identifier`. |
| `waiverAvailable` | No | Reused from `ServiceCost`. The terms go in `description`. |
| `dateModified`, `sourceDataset` | No | As in other profiles. |

### FeeSchedule

Either one adopted edition, such as "Master Fee Schedule 2026-27", or one living document that is
amended over time. Follow what the publisher does. `relatedLegislation` lists the resolutions or
ordinances that adopted or amended it. `validFrom` is the date an edition takes effect, which can be
months after adoption. A living document uses `dateModified` instead.

Required: `@id`, `@type`, `name`, `administeredBy`. Optional: `description`, `url`,
`relatedLegislation`, `validFrom`, `validThrough`, `dateModified`, `sourceDataset`.

The schedule does not list its fees. They are found through `isPartOf`.

### Prices

A price is a `UnitPriceSpecification`. A price made of parts is a `CompoundPriceSpecification` holding
two or more of them. Both are schema.org types.

| Case | How to say it |
|---|---|
| Flat fee | `price` and `priceCurrency` |
| Free | `price` 0 |
| Per unit or per hour | Add `unitText`, such as "hour" |
| Rate on value | $8.37 per $1,000: `price` 8.37, `referenceQuantity` 1,000 |
| "Or fraction thereof" | Add `billingIncrement` |
| Percentage or multiple of a fee | `percentage` and `percentageOf`. Three times a fee is 300. |
| Percentage of something else | `percentage` and `unitText`, such as "project valuation" |
| Minimum charge or cap | `minPrice` or `maxPrice`, on a part or on the whole price |
| Tier by value | `eligibleTransactionVolume` with a low and a high value |
| Tier by count or size | `eligibleQuantity` |
| "Up to $0.25 per kWh" | `maxPrice` and `unitText`, with no `price` |
| Minimum hours | `minPrice`, as the hours times the rate |
| Base plus a rate | `CompoundPriceSpecification` with two `priceComponent` entries |
| Different rate on each part | `CompoundPriceSpecification`, each entry with its own range |
| Resident, senior or nonprofit rate | A second entry with its own `name` |
| New price next year | A second entry with its own `validFrom` |
| Actual cost, or set elsewhere | `chargeBasis` and a `description`. No price needed. |

Two rules decide how to read them:

- Entries in `priceSpecification` are **alternatives**. They are never added together.
- Entries in `priceComponent` are **added together**. An entry with a range covers only the part of
  the amount inside that range. An entry with no range covers all of it.

A range is `eligibleTransactionVolume` for money or `eligibleQuantity` for a count or size. On a
whole price it says **when** the price applies. On a component it says **which part** it covers.

When one row has several columns, such as resident and non-resident, the row is the fee and each
column is a named price.

Publish each tier's base as printed. Do not work it out from the tier below: San Ramon's rates are
rounded, so the sums drift. At $10,000,000 the sum is $47,206 and the printed base is $42,706.

This is one tier of San Ramon's building permit fee, moved to the example government:

```json
{
  "@id": "https://example.gov/id/fee/building-permit",
  "@type": "Fee",
  "name": "Building permit fee",
  "category": "Building and safety",
  "isPartOf": [{"@id": "https://example.gov/id/fee-schedule/2026-27"}],
  "administeredBy": {"@id": "https://example.gov/id/organization/community-development"},
  "priceSpecification": [
    {
      "@type": "CompoundPriceSpecification",
      "name": "Projects valued from $25,000 to $50,000",
      "validFrom": "2026-07-01",
      "eligibleTransactionVolume": {
        "@type": "PriceSpecification", "minPrice": 25000, "maxPrice": 50000, "priceCurrency": "USD"
      },
      "priceComponent": [
        {"@type": "UnitPriceSpecification", "name": "Base", "price": 831, "priceCurrency": "USD"},
        {
          "@type": "UnitPriceSpecification",
          "name": "Each additional $1,000 or fraction",
          "price": 34,
          "priceCurrency": "USD",
          "referenceQuantity": {"@type": "QuantitativeValue", "value": 1000, "unitText": "USD"},
          "billingIncrement": 1000,
          "eligibleTransactionVolume": {
            "@type": "PriceSpecification", "minPrice": 25000, "maxPrice": 50000, "priceCurrency": "USD"
          }
        }
      ]
    }
  ]
}
```

## Rules to enforce

JSON Schema:

- A price needs `priceCurrency`, as a three-letter code.
- Each entry has `price`, `minPrice`, `maxPrice` or `percentage`, or else a `description`.
- No price or percentage is below zero.
- `actualCost` and `setElsewhere` need a `description`.

SHACL:

- `administeredBy` points at a government organization, not a place.
- `isPartOf` points at a `FeeSchedule`.
- `relatedLegislation` points at `Legislation`.
- `scheduledFee` and `percentageOf` point at a `Fee`.

`tools/validate.py`:

- A price or schedule cannot end before it starts, and a low value cannot exceed its high value.
- A fee cannot be a percentage of itself, directly or through other fees.
- A service cost with `scheduledFee` cannot also carry `amount` or `free: true`.
- At Standard conformance, every price needs a `validFrom`, or its schedule needs a date. A living
  schedule rarely dates each price.

The permit's charged `fee` is **not** checked against the schedule. Waivers, tiers and old rates
make a mismatch normal.

## Out of scope

- Taxes and utility rates. Water and sewer rates depend on formulas and past use.
- A code list that separates fees from fines. Many schedules mix them, so a publisher may
  list fines and penalties as fees, with a `category` such as "Fines". Salt Lake City leaves them out.
- A fee calculator
- Staff hourly rates and inflation factors printed beside fees
- A link from a fee to the `Fund` it pays into. It can be added later without breaking anything.
- Changes to the organization model

## Build order

1. **Paper test.** Done for six US schedules, England's planning fees, HSDS and CPSV-AP.
2. **Profile.** Done. Schemas, terms, context, shapes, validator rules, examples and docs, in one branch.
3. **Pilot.** Done, with 76 fees and 182 prices. The reuse terms could not be read, because the
   city's main site refuses automated requests too, so only facts are committed. The model held, with
   one rule added for "up to" rates. See `examples/pilot-slc-fees/README.md`. The step as planned:
   publish part of Salt Lake City's schedule as `examples/pilot-slc-fees`, with a README
   listing what did not fit. It is a real HTML table, so prices stay beside their names, and most
   rows cite the city code. The PDF schedules lose that link when their text is pulled out. Check
   reuse terms first. The site refuses automated downloads, so work only from the copy saved by
   hand. `ROADMAP.md` asks for a real pilot before a new profile, so the profile is not done until
   this passes.

The downloaded sources are in `data/source/fees/`, with a manifest. Do not commit them: their reuse
terms are unchecked and this repo is public.

The `1.0.0` release does not need this profile. Do not hold the release for it.

## Files for step 2

New:

- `profiles/fees/README.md`
- `profiles/fees/schema/fee.schema.json`
- `profiles/fees/schema/fee-schedule.schema.json`
- `profiles/fees/schema/price.schema.json`
- `profiles/fees/codelists/charge-basis.json`
- `examples/example-gov/fees.jsonld`
- `examples/_invalid/fees.jsonld`

Changed:

- `vocabulary/schemagov.ttl`: three new terms, wider use of `administeredBy`,
  `relatedLegislation` and `waiverAvailable`, new wording for `fee`
- `context/v1/context.jsonld`: the new terms, `priceSpecification` and
  `priceComponent`.
  Without this, `Fee` expands to a schema.org term that does not exist (tested).
- `shapes/schemaGov.shapes.ttl`
- `tools/validate.py`: `PROFILE_DIRS`, `SCHEMA_FOR` and the rules above
- `tools/check-invalid.py`: one entry per broken fixture
- `tools/check-context.py`: add the fees fixture
- `profiles/services/schema/service.schema.json` and `README.md`: `cost.scheduledFee`
- `profiles/permits/schema/permit.schema.json` and `README.md`: `scheduledFee`, new `fee` wording
- `examples/example-gov/service-catalogue.jsonld` and `permits.jsonld`: link to fees, and add an
  "Apply for a building permit" service
- `eleventy.config.js`: publish `/v1/fees/` and its code list
- `_data/profiles.js`: the profile's site entry
- `crosswalks/hsds.md`: point `Cost Option` at the fee model
- `SPEC.md`, `README.md`, `ROADMAP.md`, `CHANGELOG.md`: profile lists and counts

## Compatibility

Everything is additive. Data that passes today still passes, unless it already uses one of the
new names, which mean nothing today. Record the new context terms in
`CHANGELOG.md`.

## Done when

- `npm run check` passes, including every existing pilot, with no change to pilot data.
- Each rule above has a broken fixture that fails for the right reason.
- The example fees cover every row of the price table, plus a waiver.
- The validator's test data includes a rate that applies above an included amount.
- A service and a permit in `example-gov` both link to a fee.
- The new profile page and changed pages meet the site's accessibility bar in light and dark.
- The Salt Lake City pilot validates.
