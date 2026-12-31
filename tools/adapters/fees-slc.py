#!/usr/bin/env python3
"""Convert part of Salt Lake City's Consolidated Fee Schedule into the schemaGov fees profile.

Source: https://tools.slc.gov/feeschedule/ . The site refuses automated downloads, so this
script never fetches anything. It reads a copy that a person saved from a browser:

    python3 tools/adapters/fees-slc.py --input <saved page.html> --out examples/pilot-slc-fees

The city's reuse terms have not been read, so only facts are carried: short fee names, prices,
units, dates and code sections. The city's notes are not copied. Every `description` is written
here, in our own words.

The schedule is a table made for reading, with no ids and no fixed columns. So the list of fees
below says which row each fee comes from, and what kind of price the row holds. No price is typed
in: each one is read from the saved copy, and a row that is missing or has changed shape stops
the run.
"""
import argparse
import html
import json
import pathlib
import re

BASE = "https://www.slc.gov/id"
CTX = "https://schema.govfresh.com/v1/context.jsonld"
CITY = {"@id": f"{BASE}/organization/salt-lake-city", "name": "Salt Lake City"}
SCHEDULE = {"@id": f"{BASE}/fee-schedule/consolidated", "name": "Consolidated Fee Schedule"}

# The license prices are printed as "Before Sept' 26" and "Effective Sept' 26".
BEFORE = {"validThrough": "2026-08-31"}
AFTER = {"validFrom": "2026-09-01"}
SUMMER, WINTER = "April 1 to November 15", "November 16 to March 31"

MONEY = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)")


def num(text):
    value = float(text.replace(",", ""))
    return int(value) if value == int(value) else value


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Source:
    """The saved page as rows of plain text, grouped by the page number printed on them."""

    def __init__(self, path):
        text = path.read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"(?is)<(style|script)\b.*?</\1>", "", text)
        self.pages, page = {}, None
        for row in re.findall(r"(?is)<tr\b.*?</tr>", text):
            cells = [
                " ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                for c in re.findall(r"(?is)<t[dh]\b.*?</t[dh]>", row)
            ]
            marker = re.search(r"Page (\d+)$", " ".join(cells).strip())
            if marker:
                page = int(marker.group(1))
                amended = re.search(r"Amended (\d+)/(\d+)/(\d{4}) by Ord\. (\d{4}) - (\d+)", " ".join(cells))
                self.amended = amended.groups()
            elif any(cells):
                self.pages.setdefault(page, []).append(cells)

    def row(self, page, label, nth=0, after=None):
        """The cells that follow `label` on `page`. `after` starts the search below another row."""
        rows = self.pages[page]
        if after:
            start = next((i for i, r in enumerate(rows) if after in r), None)
            if start is None:
                raise SystemExit(f"page {page}: no row '{after}'")
            rows = rows[start + 1:]
        found = [r[r.index(label) + 1:] for r in rows if label in r]
        if len(found) <= nth:
            raise SystemExit(f"page {page}: no row '{label}' (number {nth + 1})")
        return found[nth]

    def money(self, page, label, col=0, **where):
        cell = self.row(page, label, **where)[col]
        match = MONEY.search(cell)
        if not match:
            raise SystemExit(f"page {page}: '{label}' has no price in column {col + 1}: '{cell}'")
        return num(match.group(1))

    def says(self, page, label, text, col=0, **where):
        cell = self.row(page, label, **where)[col]
        if text.lower() not in cell.lower():
            raise SystemExit(f"page {page}: '{label}' no longer says '{text}': '{cell}'")


def price(amount=None, name=None, unit=None, **extra):
    p = {"@type": "UnitPriceSpecification"}
    if name:
        p["name"] = name
    if amount is not None:
        p["price"] = amount
    if amount is not None or "minPrice" in extra or "maxPrice" in extra:
        p["priceCurrency"] = "USD"
    if unit:
        p["unitText"] = unit
    p.update(extra)
    return p


def compound(parts, name=None, **extra):
    p = {"@type": "CompoundPriceSpecification"}
    if name:
        p["name"] = name
    if "maxPrice" in extra:
        p["priceCurrency"] = "USD"
    p.update(extra)
    p["priceComponent"] = parts
    return p


def size(low=None, high=None, unit=None):
    q = {"@type": "QuantitativeValue"}
    if low is not None:
        q["minValue"] = low
    if high is not None:
        q["maxValue"] = high
    if unit:
        q["unitText"] = unit
    return q


def value(low=None, high=None):
    v = {"@type": "PriceSpecification"}
    if low is not None:
        v["minPrice"] = low
    if high is not None:
        v["maxPrice"] = high
    v["priceCurrency"] = "USD"
    return v


def per(amount, unit):
    return {"@type": "QuantitativeValue", "value": amount, "unitText": unit}


def actual_cost(text):
    return price(name="Actual cost", chargeBasis="actualCost", description=text)


def build(src):
    fees = []

    def fee(name, category, section, prices, key=None, **extra):
        node = {
            "@id": f"{BASE}/fee/{key or slug(name)}",
            "@type": "Fee",
            "name": name,
            "category": category,
            "isPartOf": [SCHEDULE],
            "administeredBy": CITY,
            "priceSpecification": prices,
        }
        if section:
            # A bare number is a section of the city code. Others name their own source.
            node["citation"] = [section if section[0].isalpha() else f"Salt Lake City Code {section}"]
        node.update(extra)
        fees.append(node)
        return {"@id": node["@id"], "name": name}

    # --- Business licensing, pages 14 to 16 ---------------------------------------
    cat = "Business Licensing"

    def dated(page, label, unit=None, name=None, **where):
        """A row with a price before September 2026 and a price from then on."""
        cells = src.row(page, label, **where)
        out = []
        if cells[0]:
            out.append(price(num(MONEY.search(cells[0]).group(1)), name, unit, **BEFORE))
        out.append(price(num(MONEY.search(cells[1]).group(1)), name, unit, **AFTER))
        return out

    base = fee("Base business license fee", cat, "5.04.070", [
        p for label, name in [
            ("Home Occupation Businesses", "Home occupation"), ("Commercial", "Commercial"),
            ("Booth Rental", "Booth rental"), ("Residential Rental", "Residential rental"),
        ] for p in dated(14, label, name=name)
    ])
    fee("Business license employee fee", cat, None, dated(14, "Employee Fee", "employee per year"),
        description="For a business with more than one employee.")

    for page, label, name, unit, section in [
        (14, "Amusement Devices", "Amusement device license", "device per year", "5.70.040"),
        (14, "Auctioneer", "Auctioneer license", "auctioneer", "5.16.060"),
        (14, "Auction House, Transient", "Transient auction house license", "day", "5.16.180"),
        (14, "Auto Dealers New/Used", "Auto dealer license", "year", "5.76.120"),
        (14, "Banquet/Catering", "Alcohol license, banquet or catering", "year", "5.90.010"),
        (14, "Bar or Tavern", "Alcohol license, bar or tavern", "year", "5.90.010"),
        (14, "Microbrew pub", "Alcohol license, microbrew pub", "year", "5.90.010"),
        (14, "Reception/Event Center", "Alcohol license, reception or event center", "year", "5.90.010"),
        (14, "Restaurant", "Alcohol license, restaurant", "year", "5.90.010"),
        (14, "Retail Alcohol/Beer", "Alcohol license, retail", "year", "5.90.010"),
        (14, "Single Event", "Alcohol license, single event", "event", "5.90.010"),
    ]:
        fee(name, cat, section, dated(page, label, unit))

    def anywhere(label):
        for page in (14, 15, 16):
            if any(label in r for r in src.pages[page]):
                return page
        raise SystemExit(f"business licensing: no row '{label}'")

    for label, name, unit, section in [
        ("Childcare Facilities", "Childcare facility license", "year", "5.76.120"),
        ("Construction Business", "Construction business license", "year", "5.76.120"),
        ("Grocery/Convenience Stores", "Grocery or convenience store license", "year", "5.76.120"),
        ("Hardware Stores", "Hardware store license", "year", "5.76.120"),
        ("Food/Restaurant/Café", "Restaurant or café license", "year", "5.76.120"),
        ("Theater, live", "Live theater license", "exhibition room per year", "5.90.010"),
        ("Pawnbroker", "Pawnbroker license", "year", "5.48.030"),
        ("Hotel", "Hotel room fee", "room per year", "5.56.040"),
        ("Bed & Breakfast", "Bed and breakfast room fee", "room per year", "5.56.040"),
        ("Solicitor", "Solicitor license", "person", "5.64.280"),
        ("Shared Mobility per Device", "Shared mobility device fee", "device", None),
        ("Shared Mobility per Ride", "Shared mobility ride fee", "ride", None),
    ]:
        fee(name, cat, section, dated(anywhere(label), label, unit))

    page = anywhere("Beer Sales Application Fee")
    src.says(page, "Beer Sales Application Fee", "no charge")
    fee("Beer sales application fee", cat, "5.51.030", [price(0)])

    page = anywhere("Booting")
    src.says(page, "Booting", "Base License Fee")
    fee("Vehicle booting business license", cat, "5.76.120",
        [price(percentage=100, percentageOf=[base])])

    page = anywhere("Ice Cream Truck Operator Application Fee")
    src.says(page, "Ice Cream Truck Operator Application Fee", "no more than")
    fee("Ice cream truck operator application fee", cat, "5.64.580",
        [price(maxPrice=src.money(page, "Ice Cream Truck Operator Application Fee"))])

    page = anywhere("Licenses Requiring a Special Public Hearing")
    src.says(page, "Licenses Requiring a Special Public Hearing", "plus actual costs", 2)
    fee("License that needs a special public hearing", cat, "5.02.240", [
        compound([
            price(src.money(page, "Licenses Requiring a Special Public Hearing", col), "Base"),
            actual_cost("What the hearing costs the city."),
        ], **when) for col, when in ((0, BEFORE), (1, AFTER))
    ])

    with_cert = "Rental Dwelling License with Good Landlord Certification (Per Ordinance)"
    without = "Rental Dwelling License without Good Landlord Certification (Per Ordinance)"
    page = anywhere(with_cert)
    fee("Rental dwelling license, per unit", cat, "5.14.040", [
        price(src.money(page, "Dwelling units", after=with_cert), "With Good Landlord certification", "rental unit"),
        price(src.money(anywhere(without), "Dwelling units", after=without),
              "Without Good Landlord certification", "rental unit"),
    ])

    # --- Cemetery, page 17 ----------------------------------------------------------
    cat = "Cemetery"

    def adult_infant(label_resident, label_other, after):
        return [
            price(src.money(17, label, col, after=after), f"{who}, {age}")
            for label, who in ((label_resident, "Resident"), (label_other, "Non-resident"))
            for col, age in ((0, "adult"), (1, "infant"))
        ]

    fee("Burial rights", cat, "15.24.120", adult_infant("Resident", "Non-resident", "Burial Rights (sale of graves)"))
    fee("Cemetery continuing care fee", cat, "15.24.120", adult_infant("Resident", "Non-resident", "Continuing Care Fees"))
    fee("Transfer of burial rights", cat, "15.24.180", [price(src.money(17, "Transfer of Burial Rights"))])
    fee("Opening and closing a single grave", cat, "15.24.290",
        adult_infant("Residents", "Non-residents", "Single grave:"))
    fee("Opening and closing for cremated remains", cat, "15.24.290", [
        price(src.money(17, "Residents", after="Cremains"), "Resident"),
        price(src.money(17, "Non-residents", after="Cremains"), "Non-resident"),
    ])
    fee("Cemetery after-hours surcharge", cat, "15.24.290", [
        price(src.money(17, "After 4PM any day"), "After 4 p.m. on any day", "hour"),
        price(src.money(17, "Saturday"), "Saturday", "day"),
        price(src.money(17, "Sunday or holiday"), "Sunday or holiday", "hour"),
    ], description="Added to the opening and closing fee.")

    # --- Community and Neighborhoods, pages 18 to 20 ----------------------------------
    cat = "Community and Neighborhoods"
    src.says(18, "Boarding Administrative Costs", "plus actual costs", 1)
    fee("Building boarding administrative cost", cat, "18.48.100", [compound([
        price(src.money(18, "Boarding Administrative Costs"), "Base"),
        actual_cost("What the city spends to board or secure the building."),
    ])])
    fee("Boarded building registration", cat, "18.48.215", [
        price(src.money(18, label), name, "parcel", eligibleQuantity=years)
        for kind in ("Residential", "Nonresidential")
        for label, name, years in (
            (f"{kind} Years 1 & 2", f"{kind}, years 1 and 2", size(1, 2, "year")),
            (f"{kind} Years 3 -5" if kind == "Residential" else f"{kind} Years 3 - 5",
             f"{kind}, years 3 to 5", size(3, 5, "year")),
            (f"{kind} Years 6 or more", f"{kind}, year 6 or later", size(6, None, "year")),
        )
    ])
    fee("Stop work order violation", cat, "18.24.040.B", [price(src.money(18, "Violation of Stop Work Order"))])
    fee("Building condition violation", cat, "18.50.100.D", [
        price(src.money(18, "Substandard condition"), "Substandard condition"),
        price(src.money(18, "Hazardous condition"), "Hazardous condition"),
        price(src.money(18, "Imminent danger condition"), "Imminent danger condition"),
    ])

    tiers = []
    pattern = re.compile(
        r"\$([\d,.]+) for the first \$([\d,]+) plus \$([\d,.]+) for each additional \$([\d,]+) or fraction")
    building_page = next(p for p in (18, 19) if any("Total project valuation:" in r for r in src.pages[p]))
    for cells in src.pages[building_page]:
        cells = [c for c in cells if c]
        bounds = re.match(r"\$([\d,.]+) (?:- \$([\d,.]+)|and up)$", cells[0]) if cells else None
        if not bounds or cells[-1] != "18.32.035":
            continue
        low, high = num(bounds.group(1)), num(bounds.group(2)) if bounds.group(2) else None
        name = f"Valued from ${bounds.group(1)}" + (f" to ${bounds.group(2)}" if high else "")
        parts = pattern.match(cells[1])
        if not parts:
            tiers.append(price(num(MONEY.match(cells[1]).group(1)), name, eligibleTransactionVolume=value(low, high)))
            continue
        first, start, rate, step = (num(g) for g in parts.groups())
        tiers.append(compound([
            price(first, "Base"),
            price(rate, f"Each additional ${step:,} or fraction", referenceQuantity=per(step, "USD"),
                  billingIncrement=step, eligibleTransactionVolume=value(start, high)),
        ], name, eligibleTransactionVolume=value(low, high)))
    if len(tiers) != 8:
        raise SystemExit(f"building permit: expected 8 tiers, found {len(tiers)}")
    fee("Building permit fee", cat, "18.32.035", tiers)

    areas = []
    demolition_page = next(p for p in (19, 20) if any("Demolition Permit Application Fees" in r for r in src.pages[p]))
    for cells in src.pages[demolition_page]:
        cells = [c for c in cells if c]
        bounds = re.match(r"([\d,]+) - ([\d,]+) sq\. feet$", cells[0]) if cells else None
        if bounds and cells[-1] == "18.64.030":
            low, high = num(bounds.group(1)), num(bounds.group(2))
            areas.append(price(num(MONEY.match(cells[1]).group(1)), f"{low:,} to {high:,} square feet",
                               eligibleQuantity=size(low, high, "square foot")))
    if len(areas) != 16:
        raise SystemExit(f"demolition permit: expected 16 tiers, found {len(areas)}")
    over, step = src.money(demolition_page, "Square feet over 32,000"), 500
    src.says(demolition_page, "Square feet over 32,000", f"per {step} sq. ft.", 1)
    areas.append(price(name="Over 32,000 square feet", eligibleQuantity=size(32001, None, "square foot"),
                       description=f"${over} for each {step} square feet over 32,000. The schedule does not "
                                   "say what this is added to, so no total is given."))
    demolition = fee("Demolition permit application fee", cat, "18.64.030", areas)
    salvage = re.match(r"(\d+)% of demolition fee", src.row(18, "Pre-demolition salvage permit")[0])
    fee("Pre-demolition salvage permit", cat, "18.64.030",
        [price(percentage=num(salvage.group(1)), percentageOf=[demolition])])

    # --- Engineering, page 26 ---------------------------------------------------------
    cat, E = "Engineering", 26

    def excavation(label, name, unit, section):
        lows = [src.row(E, "Minimum charge", n, after=label) for n in range(2)]
        rate = src.money(E, label)
        if "April" not in lows[0][1]:
            return fee(name, cat, section, [price(rate, unit=unit, minPrice=num(MONEY.search(lows[0][0]).group(1)))])
        return fee(name, cat, section, [
            price(rate, season, unit, minPrice=num(MONEY.search(low[0]).group(1)))
            for season, low in zip((SUMMER, WINTER), lows)
        ])

    digs = [
        excavation("Shallow Trenching", "Shallow trenching permit", "linear foot", "14.32.400"),
        excavation("Hard surfaced", "Excavation permit, hard surface", "square foot", "14.32.400"),
        excavation("Soft Surfaced", "Excavation permit, soft surface", "square foot", "14.32.400"),
    ]
    src.says(E, "Permit within a restricted area", "fees double")
    fee("Excavation permit in a restricted area", cat, "14.32.400",
        [price(percentage=200, percentageOf=digs, description="Twice the excavation fee that applies.")])
    excavation("Sidewalk, driveway approach", "Sidewalk or driveway approach permit", "square foot", "14.32.405")
    fee("Curb and gutter permit", cat, "14.32.405", [price(src.money(E, "Curb and gutter"), unit="linear foot")])
    src.says(E, "Pre-Notification Mailer", "First Class Postage")
    fee("Pre-notification mailer", cat, "14.32.036",
        [price(chargeBasis="setElsewhere", description="First-class postage, set by the US Postal Service.")])

    week, month = "Short term (One Week)", "Long term (One Month)"
    for label, name in [
        ("Dumpster/pod", "Dumpster or storage pod in the public way"), ("Sidewalk Canopy", "Sidewalk canopy permit"),
        ("Sidewalk closure (Detour)", "Sidewalk closure permit"),
        ("Vehicular Travel Lane closure", "Travel lane closure permit"),
        ("Bike Lane closure", "Bike lane closure permit"),
    ]:
        pages = {h: next(p for p in (26, 27) if any(h in r for r in src.pages[p])) for h in (week, month)}
        fee(name, cat, "14.32.410", [
            price(src.money(pages[week], label, after=week), "Short term", "week"),
            price(src.money(pages[month], label, after=month), "Long term", "month"),
        ])

    # --- Impact fees, page 33 -----------------------------------------------------------
    cat = "Impact Fees"
    uses = ["Single family", "Multi-family", "Office", "Industrial", "Commercial or retail"]
    for label, name, section in [
        ("Fire", "Fire impact fee", "18.98.160"), ("Park", "Park impact fee", "18.98.090"),
        ("Police", "Police impact fee", "18.98.160"), ("Transportation*", "Transportation impact fee", "18.98.090"),
    ]:
        fee(name, cat, section, [
            price(src.money(33, label, col), use, "dwelling unit") if col < 2 else
            price(src.money(33, label, col), use, referenceQuantity=per(1000, "square foot"))
            for col, use in enumerate(uses)
        ])
    src.says(33, "Storm Water", "Per 1/4 acre", 1)
    fee("Storm water impact fee", cat, "17.81.400",
        [price(src.money(33, "Storm Water"), referenceQuantity=per(0.25, "acre"))])
    fee("Independent impact fee calculation deposit", cat, "18.98.160", [
        price(src.money(33, "Developers Independent Calculation Deposit"), chargeBasis="depositAgainstCost",
              description="The final amount can be higher or lower, based on what the work costs.")])

    # --- Parking and traffic, page 34 -----------------------------------------------------
    cat, P = "Parking and Traffic", 34
    fee("Parking meter rate", cat, "12.56.170",
        [price(src.money(P, "Parking Meter Rates"), "Monday to Saturday, 8 a.m. to 10 p.m.", "hour")])
    src.says(P, "Electric Vehicle Charging", "up to")
    fee("Electric vehicle charging", cat, "12.56.600",
        [price(maxPrice=src.money(P, "Electric Vehicle Charging"), unit="kilowatt-hour")])
    daily = src.row(P, "Library Daily Rates")
    if "half hour" not in daily[0] or "First half hour free" not in daily[1]:
        raise SystemExit("library parking: the row has changed")
    fee("Library parking", cat, "12.56.580", [compound([
        price(0, "First half hour", eligibleQuantity=size(0, 0.5, "hour")),
        price(num(MONEY.search(daily[0]).group(1)), "Each half hour after that",
              referenceQuantity=per(0.5, "hour"), eligibleQuantity=size(0.5, None, "hour")),
    ], maxPrice=num(MONEY.search(daily[1]).group(1)),
        description="The most charged in one day. Library patrons can get more free time.")])
    fee("Vehicle relocation fee", cat, "12.56.540", [
        price(src.money(P, "Vehicle Relocation Fee - Small"), "Small", eligibleQuantity=size(None, 10000, "pound")),
        price(src.money(P, "Vehicle Relocation Fee - Mid"), "Medium", eligibleQuantity=size(10001, 26000, "pound")),
        price(src.money(P, "Vehicle Relocation Fee - Large"), "Large", eligibleQuantity=size(26001, None, "pound")),
    ])
    fee("Business parking permit", cat, "12.56.580", [price(src.money(P, "Business Parking Permit"))])
    fee("Traffic school", cat, "12.8.150", [
        price(src.money(P, "Traffic School", after="Traffic School"), "Standard"),
        price(src.money(P, "Traffic School - Tier II"), "Tier II"),
        price(src.money(P, "Traffic School - Tier III"), "Tier III"),
    ])

    # --- Police, page 35 --------------------------------------------------------------------
    cat, P = "Police", 35
    src.says(P, "Fingerprinting", "65+ exempt", 1)
    fee("Fingerprinting", cat, "2.10.010", [
        price(src.money(P, "Fingerprinting"), "Under age 65", "card"), price(0, "Age 65 or older", "card")])
    src.says(P, "Photos", "1st 100 photos", 1)
    fee("Police photos", cat, None, [compound([
        price(src.money(P, "Photos"), "First 100 photos"),
        price(src.money(P, "Photos", 1), "Each additional 100 photos", referenceQuantity=per(100, "photo"),
              eligibleQuantity=size(100, None, "photo")),
    ])])
    for label, name in [("Light Duty", "light"), ("Medium Duty", "medium"), ("Heavy Duty", "heavy")]:
        src.says(P, label, "each additional 15 minutes", 1)
    fee("Police tow, base rate", cat, "12.96.025", [
        compound([
            price(src.money(P, label), "Base"),
            price(src.money(P, label, 1), "Each additional 15 minutes", referenceQuantity=per(0.25, "hour"),
                  description="The schedule does not say how long the base rate covers."),
        ], name, eligibleQuantity=weight)
        for label, name, weight in [
            ("Light Duty", "Light duty", size(None, 10000, "pound")),
            ("Medium Duty", "Medium duty", size(10001, 26000, "pound")),
            ("Heavy Duty", "Heavy duty", size(26001, None, "pound")),
        ]
    ])

    # --- Records and elections, page 40 -------------------------------------------------------
    cat, R = "Records and Elections", 40
    fee("Candidate filing fee", cat, "2.68.010",
        [price(src.money(R, "File"), "Mayor"), price(src.money(R, "File", 1), "City council")])
    src.says(R, "GRAMA Staff Time", "quarter hour", 1)
    fee("Staff time for a public records request", cat, None, [compound([
        price(0, "First 15 minutes", eligibleQuantity=size(0, 0.25, "hour")),
        price(src.money(R, "GRAMA Staff Time"), "After the first 15 minutes", "hour",
              referenceQuantity=per(1, "hour"), billingIncrement=0.25, eligibleQuantity=size(0.25, None, "hour")),
    ])])
    fee("Paper copy of a public record", cat, "2.64.040", [price(src.money(R, "Paper photocopies"), unit="copy")])
    big = 'Larger than 24" x 36"'
    src.says(R, big, "not more than")
    src.says(R, big, "per square foot")
    fee("Mylar or vellum print", cat, "2.64.040", [
        price(name="24 by 36 inches", maxPrice=src.money(R, '24" x 36"')),
        price(name="Larger than 24 by 36 inches", maxPrice=src.money(R, big), unit="square foot"),
    ])
    fee("Declaration of mutual commitment", cat, "10.3.050", [price(src.money(R, "Declaration of Mutual Commitment"))])
    src.says(R, "Termination of Declaration of Mutual Commitment", "no charge")
    fee("Ending a declaration of mutual commitment", cat, "10.03.030", [price(0)])

    ids = [f["@id"] for f in fees]
    if len(ids) != len(set(ids)):
        raise SystemExit("two fees share an @id")
    return fees


def write(out, name, graph):
    text = json.dumps({"@context": CTX, "@graph": graph}, indent=2, ensure_ascii=False)
    (out / name).write_text(text + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, type=pathlib.Path, help="the page, saved by hand from a browser")
    ap.add_argument("--out", required=True, type=pathlib.Path)
    args = ap.parse_args()
    src = Source(args.input)
    fees = build(src)
    month, day, year, ord_year, ord_no = src.amended
    ordinance = {"@id": f"{BASE}/ordinance/{ord_year}-{ord_no}", "name": f"Ordinance {ord_year}-{ord_no}"}
    place = {"@id": f"{BASE}/jurisdiction/salt-lake-city", "name": "Salt Lake City"}
    local = [{"@type": "PropertyValue", "propertyID": "gs:local", "value": "salt-lake-city"}]

    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out, "jurisdictions.jsonld", [
        {"@id": place["@id"], "@type": "City", "name": "Salt Lake City", "governmentLevel": "municipal",
         "identifier": local}])
    write(args.out, "organizations.jsonld", [
        {"@id": CITY["@id"], "@type": "GovernmentOrganization", "name": "Salt Lake City",
         "organizationClassification": "government", "governmentLevel": "municipal", "areaServed": place,
         "identifier": local}])
    write(args.out, "legislation.jsonld", [
        {"@id": ordinance["@id"], "@type": "Legislation", "legislationIdentifier": f"{ord_year}-{ord_no}",
         "name": ordinance["name"], "legislationType": "ordinance", "legislationJurisdiction": place}])
    write(args.out, "fees.jsonld", [{
        "@id": SCHEDULE["@id"], "@type": "FeeSchedule", "name": SCHEDULE["name"],
        "description": "A selection of the fees in the city's schedule.",
        "url": "https://tools.slc.gov/feeschedule/", "administeredBy": CITY, "relatedLegislation": [ordinance],
        "dateModified": f"{year}-{int(month):02}-{int(day):02}"}] + fees)
    prices = sum(len(f["priceSpecification"]) for f in fees)
    print(f"{len(fees)} fees, {prices} prices, schedule amended {year}-{month}-{day}")


if __name__ == "__main__":
    main()
