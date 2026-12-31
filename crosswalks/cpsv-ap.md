# CPSV-AP crosswalk

[CPSV-AP](https://semiceu.github.io/CPSV-AP/releases/3.2.0/) is the European Union's shared way to
describe public services. Only its `Cost` class is mapped here, onto the `fees` profile.

| CPSV-AP 3.2.0 | schemaGov |
|---|---|
| `Cost` | `Fee` |
| `Cost.identifier` | the fee's `@id`, or `identifier` for a local code |
| `Cost.has value` | `price` |
| `Cost.currency` | `priceCurrency`. CPSV-AP uses a code list address, schemaGov the three-letter code. |
| `Cost.description` | `description` |
| `Cost.is defined by` | `administeredBy`, when the body that sets the fee also charges it |
| `Cost.if accessed through` | a named price, such as "Online" |
| `Public Service.has cost` | `cost.scheduledFee` |

## Deliberate differences

**Who sets the fee and who charges it can differ.** `administeredBy` is the body that charges it. When
another body sets the amount, use `chargeBasis: "setElsewhere"` and name that body in `description`.

**Prices have structure.** CPSV-AP gives a cost one number and a text note. Tiers, rates, percentages
and dates have no CPSV-AP field, so they are lost when converting to it.
