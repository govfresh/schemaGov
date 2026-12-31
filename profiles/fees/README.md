# `fees` profile — Fees and fee schedules

**Status:** implemented, tested on Salt Lake City's schedule · **Depends on:** `_core`, `code` · **Standard:** [Open Referral / HSDS](https://docs.openreferral.org), [CPSV-AP](https://semiceu.github.io/CPSV-AP/releases/3.2.0/) · **schema.org:** `UnitPriceSpecification`, `CompoundPriceSpecification`

## The gap this fills

Most governments publish their fees as a long PDF. A resident cannot tell what a permit will cost,
and nobody can compare one city with another. This profile says what each fee is, how much it is,
what law sets it, who charges it, and when each price applies.

## What schema.org already gives

More than expected. `UnitPriceSpecification` and `CompoundPriceSpecification` cover flat prices,
rates, tiers, minimums, caps and dates. What schema.org lacks is the **fee itself**, a price that
is a **percentage of another fee**, and a way to say that a price is a **deposit** or is **set by
someone else**. Those are minted.

## Three things that are easy to confuse

| | What it is | Where it lives |
|---|---|---|
| **Fee** | The published price. It lasts, and keeps its `@id` when the price changes. | `Fee` |
| **Amount charged** | What one applicant was charged. | `fee` on their `GovernmentPermit` |
| **Cost of a service** | What a resident sees when they look up a service. | `cost` on a `GovernmentService` |

A service or permit points at the fee with `scheduledFee`. The fee does not point back. Two lists of
the same links would drift apart.

A service with one simple price can keep using `cost.amount`. It must not use both.

A `GovernmentPermit` is one permit given to one applicant, not a kind of permit. To say what a
building permit costs, link the fee to the service "Apply for a building permit".

## Fee schedules

A `FeeSchedule` is either one adopted edition, such as "Master Fee Schedule 2025-26", or one living
document that is amended over time. Real governments do both, so follow the publisher. It does not
list its fees. Each fee names its schedule with `isPartOf`.

## How to say a price

| Case | Fields |
|---|---|
| Flat fee | `price` and `priceCurrency` |
| Free | `price` 0 |
| Per hour, page or year | Add `unitText` |
| $8.37 per $1,000 | `price` 8.37, `referenceQuantity` 1000 |
| "Or fraction thereof" | Add `billingIncrement` |
| 55% of another fee | `percentage` 55 and `percentageOf` |
| 3.2% of project value | `percentage` 3.2 and `unitText` |
| Minimum or cap | `minPrice` or `maxPrice` |
| "Up to $0.25 per kWh" | `maxPrice` 0.25 and `unitText`, with no `price` |
| Two-hour minimum at $195 | `price` 195, `unitText` "hour", `minPrice` 390 |
| Tier by value | `eligibleTransactionVolume` |
| Tier by count or size | `eligibleQuantity` |
| Base plus a rate | `CompoundPriceSpecification` with `priceComponent` |
| Resident and non-resident | Two prices, each with a `name` |
| New price next year | A second price with its own `validFrom` |
| Actual cost, or set by the state | `chargeBasis` and a `description` |

`examples/example-gov/fees.jsonld` has most of these.

## Two rules for reading prices

**Prices in `priceSpecification` are alternatives.** They are never added together. One is for
another tier, another customer or another date.

**Parts in `priceComponent` are added together.** A part with a range covers only the amount inside
that range. A part with no range covers all of it. So "5% of the first $100,000 and 2% above that"
is two parts, and "$670 plus $9 for each $1,000 over $25,000" is a base with no range and a rate
with one.

A cap or minimum on the whole price goes beside `priceComponent`, not inside a part.

`minPrice` and `maxPrice` beside a `price` or `percentage` limit the **total**. On their own, they limit
the **rate** for one `unitText`.

Publish each tier's base as printed. Do not work it out from the tier below. Printed rates are often
rounded, and the sums drift.

## Naming fees

A schedule often puts "2nd offense" under the heading "Impound fees". On its own that name means
nothing, so write "Impound fee, second offense". Put the heading in `category`.

When a row has several price columns, the row is the fee and each column is a named price.

## The law behind a fee

Use `relatedLegislation` when the law is published as a `Legislation` record. Use `citation` for a
law that is only printed, such as "GC 27361". Never invent an `@id` for one.

## What the validator checks

- A range cannot run backwards, and a fee cannot be a percentage of itself.
- A service cannot give both `scheduledFee` and `amount`, or point at a fee and say it is free.
- At Standard conformance, each price needs a `validFrom`, or its schedule needs a date.

It does **not** compare a permit's charged `fee` with the schedule. Waivers, tiers and older prices
make a difference normal.

## Limits

- **Not modelled:** seasonal prices, prices tied to an outside index, percentage ranges, partial
  refunds and whether tax is included. Put these in `description`.
- **Taxes and utility rates** are out of scope. Water and sewer rates depend on formulas and past use.
- **Fines** may be listed as fees, because many schedules mix them. Give them a `category` such as
  "Fines and penalties".
- **One real pilot.** `examples/pilot-slc-fees` holds part of Salt Lake City's schedule, and its README
  lists what did not fit. The model was also tested by hand on fees from six US schedules and on
  England's planning fees.
