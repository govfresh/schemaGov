# Changelog

schemaGov is at `1.0.0-draft`. Until `1.0.0` is released, `v1` can change in ways that a release
would not allow ([SPEC section 6](SPEC.md#6-versioning)). Changes before this file began are in
the git history.

## 1.0.0-draft

### 2026-12-31

**Added**

- The `fees` profile: `Fee`, `FeeSchedule`, and prices with tiers, rates, percentages, minimums,
  caps and dates.
- `scheduledFee` on permits and on a service's `cost`, to point at the published fee.
- `percentage`, `percentageOf` and `chargeBasis`, with the `ChargeBasis` code list.
- `fees` as a profile a publisher manifest can route to.
- A `fees` pilot: part of Salt Lake City's fee schedule, in `examples/pilot-slc-fees`.

**Clarified**

- `fee` on a permit is the amount charged for that permit. Its meaning in the data is unchanged.
- `minPrice` and `maxPrice` on a fee limit the rate when there is no `price` or `percentage`, as in
  "up to $0.25 per kWh". Beside one, they limit the total.

**Changes how `v1` expands**

- `Fee`, `FeeSchedule`, `scheduledFee`, `percentage`, `percentageOf` and `chargeBasis` are now
  mapped to `gs:` terms. They used to expand to schema.org terms that do not exist.

### 2026-11-27

**Stricter: data that passed before may now fail**

- An identifier's `propertyID` must be a registered token, `local:<scheme>`, `org-id:<prefix>`,
  or an `http`, `https` or `urn` IRI. An unprefixed code such as `erp-org-unit` is an error.
- `iri` and `date-time` formats are checked. An IRI must be absolute. A date-time needs a time zone.
- `OrganizationRole`, `EmployeeRole`, `Role`, `LegislationObject` and `NGO` records are checked
  against their schemas.
- `fund`, `program` and `project` on a budget line must point at a record of that type.
- `geoWithin` and `geoOverlaps` on a jurisdiction must point at a place.
- A tender's `procuringEntity` must point at a government organization.
- A validator whose Python packages are missing fails instead of reporting success.

**Added**

- `BudgetLine.project`.
- `projectCategory` and `estimatedCost` on projects.
- `geoWithin` and `geoOverlaps` on jurisdictions.
- A schema for non-government organizations (`NGO`), which can be a project's member or funder.
- Identifier tokens `census-geoid`, `cpv`, `unspsc` and `nigp`.
- A warning for a property that neither schema.org nor schemaGov defines.

**Changes how `v1` expands**

- `project`, `projectCategory`, `estimatedCost` and `geoWithin` are now mapped in the context. A
  document that already used one of these names now expands it to the mapped term.
- Fourteen procurement, alert and meeting properties that the schemas already used are now
  mapped to `gs:` terms: `procuringEntity`, `submissionMethodDetails`, `tenderPeriodStart`,
  `tenderPeriodEnd`, `enquiryPeriodEnd`, `date`, `contractPeriodStart`, `contractPeriodEnd`,
  `periodStart`, `periodEnd`, `web`, `contact`, `note`, `attachment`. They used to expand to
  schema.org terms that do not exist.
