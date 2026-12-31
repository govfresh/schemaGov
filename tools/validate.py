#!/usr/bin/env python3
"""Validate schemaGov instance documents.

Two independent checks:

  1. Shape      - each entity against its JSON Schema. Needs
                  `pip install jsonschema referencing`; fails if they are absent.
  2. References - every {"@id": ...} points at an entity that actually exists in the
                  document set, and no entity is declared twice. This is the check that
                  matters most here: the profile forbids inlining copies of entities, so
                  a dangling reference is the characteristic failure mode.

Usage:  python3 tools/validate.py [examples/example-gov ...]
"""
import json
import pathlib
import re
import sys
from datetime import datetime as _datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORE = ROOT / "profiles" / "_core" / "schema"
PROFILE_DIRS = [ROOT / "profiles" / d / "schema" for d in ("_core", "org", "code", "meetings", "requests", "budget", "procurement", "catalog", "alerts", "permits", "elections", "services", "projects", "policy", "statistics", "fees")]

# Properties only a statistical area or jurisdiction has. A Place carrying one of these
# without an areaType is a statistical area missing its areaType, not a facility.
AREA_ONLY_PROPERTIES = ("boundary", "geoOverlaps", "containsPlace", "jurisdictionOf", "governmentLevel")

# @type -> schema file.
SCHEMA_FOR = {
    "AdministrativeArea": "jurisdiction.schema.json",
    "Country": "jurisdiction.schema.json",
    "State": "jurisdiction.schema.json",
    "City": "jurisdiction.schema.json",
    "GovernmentOrganization": "organization.schema.json",
    "Person": "person.schema.json",
    "NGO": "ngo.schema.json",
    "OrganizationRole": "role.schema.json",
    "EmployeeRole": "role.schema.json",
    "Role": "role.schema.json",
    "Boundary": "boundary.schema.json",
    "GovernmentBuilding": "facility.schema.json",
    "CityHall": "facility.schema.json",
    "LegislativeBuilding": "facility.schema.json",
    "Courthouse": "facility.schema.json",
    "Embassy": "facility.schema.json",
    "DefenceEstablishment": "facility.schema.json",
    "CivicStructure": "facility.schema.json",
    "EventVenue": "facility.schema.json",
    "Post": "post.schema.json",
    "DataFeed": "directory.schema.json",
    "Legislation": "legislation.schema.json",
    "LegislationObject": "legislation-object.schema.json",
    "DefinedTerm": "definition.schema.json",
    "DefinedTermSet": "definition.schema.json",
    "Meeting": "meeting.schema.json",
    "EventSeries": "meeting.schema.json",
    "ServiceRequest": "service-request.schema.json",
    # services/ carries the canonical GovernmentService; both files define the
    # same type and services/ is the superset.
    "GovernmentService": "service.schema.json",
    "Budget": "budget.schema.json",
    "BudgetLine": "budget-line.schema.json",
    "Fund": "fund.schema.json",
    "Program": "program.schema.json",
    "ContractingProcess": "contracting-process.schema.json",
    "Organization": "party.schema.json",
    "PublisherManifest": "manifest.schema.json",
    "DataCatalog": "catalog.schema.json",
    "Dataset": "dataset.schema.json",
    "Alert": "alert.schema.json",
    "GovernmentPermit": "permit.schema.json",
    "Election": "election.schema.json",
    "Contest": "contest.schema.json",
    "PoliticalParty": "political-party.schema.json",
    "Project": "project.schema.json",
    "Milestone": "milestone.schema.json",
    "Observation": "observation.schema.json",
    "StatisticalVariable": "statistical-variable.schema.json",
    "Place": "place.schema.json",
    "Fee": "fee.schema.json",
    "FeeSchedule": "fee-schedule.schema.json",
}


IRI = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*:[^\s<>"{}|\\^`]+')
DATE_TIME = re.compile(r"(\d{4}-\d\d-\d\d)[Tt](\d\d:\d\d:\d\d)(\.\d+)?([Zz]|[+-]([01]\d|2[0-3]):[0-5]\d)")


def is_iri(value):
    """An absolute IRI. An http or https IRI must also name a host."""
    if not isinstance(value, str):
        return True
    if not IRI.fullmatch(value):
        return False
    scheme, rest = value.split(":", 1)
    return scheme.lower() not in ("http", "https") or bool(re.match(r"//[^/?#]+", rest))


def is_date_time(value):
    """An RFC 3339 date-time: a real date and time, with a time zone."""
    if not isinstance(value, str):
        return True
    m = DATE_TIME.fullmatch(value)
    if not m:
        return False
    try:
        _datetime.strptime(f"{m[1]} {m[2]}", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return False
    return True


def format_checker():
    """jsonschema checks `iri` and `date-time` only when extra packages are installed, and
    says nothing when they are not. They are checked here so that they always run."""
    from jsonschema import Draft202012Validator, FormatChecker

    checker = FormatChecker(formats=())
    checker.checkers = dict(Draft202012Validator.FORMAT_CHECKER.checkers)
    checker.checks("iri")(is_iri)
    checker.checks("date-time")(is_date_time)
    return checker


def defined_terms(paths):
    """Every property name that means something: the shared context's terms (including the
    ones scoped to a type), schema.org's properties, and any term a document defines itself."""
    names = set()

    def from_context(context):
        for part in context if isinstance(context, list) else [context]:
            if not isinstance(part, dict):
                continue
            for key, value in part.items():
                if not key.startswith("@"):
                    names.add(key)
                if isinstance(value, dict) and "@context" in value:
                    from_context(value["@context"])

    from_context(json.loads((ROOT / "context" / "v1" / "context.jsonld").read_text())["@context"])
    for path in paths:
        from_context(json.loads(path.read_text()).get("@context"))
    listed = (ROOT / "tools" / "schemaorg-properties.txt").read_text().splitlines()
    names.update(line for line in listed if line and not line.startswith("#"))
    vocabulary = (ROOT / "vocabulary" / "schemagov.ttl").read_text()
    names.update(re.findall(r"^(gs:[A-Za-z0-9_]+)", vocabulary, re.MULTILINE))
    return names


def unrecognised_properties(entities, defined):
    """{property: [@id of each entity using it]}. A name with another prefix, or a full IRI,
    belongs to someone else's vocabulary and is left alone."""
    found = {}

    def walk(node, owner):
        if isinstance(node, list):
            for item in node:
                walk(item, owner)
        elif isinstance(node, dict):
            for key, value in node.items():
                if key == "@context":
                    continue
                ours = ":" not in key or key.startswith("gs:")
                if not key.startswith("@") and ours and key not in defined:
                    found.setdefault(key, []).append(owner)
                walk(value, owner)

    for nid, node in entities.items():
        walk(node, nid)
    return found


def load_graph(paths):
    """Return (entities, sources) for every top-level node across the given files."""
    entities, sources = {}, {}
    dupes = []
    for path in paths:
        doc = json.loads(path.read_text())
        nodes = doc.get("@graph", [doc])
        for node in nodes:
            nid = node.get("@id")
            if not nid:
                continue
            if nid in entities:
                dupes.append((nid, sources[nid], path))
            entities[nid] = node
            sources[nid] = path
    return entities, sources, dupes


def collect_refs(node, path, out):
    """Every {"@id": ...} that is a reference rather than an entity declaration.

    A nested object whose only meaningful key is @id (plus display hints) is a
    reference; a nested object carrying real content is an inline entity.
    """
    if isinstance(node, dict):
        for key, val in node.items():
            if key == "@id":
                continue
            if isinstance(val, dict) and "@id" in val:
                if set(val) <= {"@id", "@type", "name"}:
                    out.append((val["@id"], f"{path}.{key}"))
                else:
                    collect_refs(val, f"{path}.{key}", out)
            else:
                collect_refs(val, f"{path}.{key}", out)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            collect_refs(item, f"{path}[{i}]", out)


def main(argv):
    targets = argv[1:] or ["examples/example-gov"]
    paths = []
    for t in targets:
        p = ROOT / t
        paths.extend(sorted(p.glob("**/*.jsonld")) if p.is_dir() else [p])
    if not paths:
        print("no .jsonld files found")
        return 1

    entities, sources, dupes = load_graph(paths)
    errors, warnings, notes = [], [], []

    for nid, first, second in dupes:
        errors.append(f"duplicate @id {nid}\n    declared in {first} and {second}")

    # --- reference integrity -------------------------------------------------
    # Terms in a published code list are declared once, in profiles/*/codelists, so a
    # reference to one (a project's phase) is not dangling just because the fixture
    # does not repeat it.
    published_terms = set()
    for cl in ROOT.glob("profiles/*/codelists/*.json"):
        for term in json.loads(cl.read_text()).get("hasDefinedTerm", []):
            tid = term.get("@id", "")
            if tid.startswith("gs:"):
                published_terms.add("https://schema.govfresh.com/v1/" + tid[3:])

    refs = []
    for nid, node in entities.items():
        collect_refs(node, nid, refs)
    for target, where in refs:
        if target not in entities and target not in published_terms:
            errors.append(f"dangling reference -> {target}\n    from {where}")

    # --- unrecognised properties ---------------------------------------------
    # The schemas allow extra properties, so a misspelled or invented one raises nothing
    # on its own. It is a warning, not an error: the document is still usable.
    for name, owners in sorted(unrecognised_properties(entities, defined_terms(paths)).items()):
        warnings.append(
            f"unrecognised property '{name}': neither schema.org nor schemaGov defines it\n"
            f"    used {len(owners)} time(s), first on {owners[0]}")

    # --- reporter privacy ----------------------------------------------------
    # Open311's POST payload carries the reporter's name, email, phone, device id
    # and account id. Those fields must not survive into published data. Documenting
    # that is not enough, so it is checked.
    PERSONAL_FIELDS = {
        "email", "telephone", "phone", "mobile",
        "firstname", "first_name", "lastname", "last_name",
        "deviceid", "device_id", "accountid", "account_id",
        "reportername", "reporter_name", "requestorname", "requestor_name",
        "requestername", "requester_name", "submittername", "submitter_name",
        "ipaddress", "ip_address", "reporter", "requestor", "requester", "submitter",
    }
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "ServiceRequest" not in types_:
            continue
        for key in node:
            if key.lower().replace("-", "_").replace("_", "") in {
                f.replace("_", "") for f in PERSONAL_FIELDS
            }:
                errors.append(
                    f"reporter personal data in published request: {nid}\n"
                    f"    field '{key}' identifies the person who reported this. "
                    f"Strip it before publishing."
                )

    # --- budget arithmetic ---------------------------------------------------
    # A budget whose lines do not sum is worse than no budget: it looks
    # authoritative and is wrong. Two things are checked, both of which are
    # arithmetic rather than opinion. Whether a budget balances is NOT checked,
    # because deficit budgets are legitimate.
    def amount_of(node):
        a = node.get("amount") or {}
        return a.get("value"), a.get("currency")

    def reporting_granularity(nodes):
        """Infer the unit a publisher rounds to, from the amounts themselves.

        Statistical fiscal data is published at a stated precision - Eurostat reports
        COFOG in millions to one decimal place - so independently rounded children
        cannot sum exactly to an independently rounded parent. Demanding exact equality
        rejects every such publisher; four of Ireland's ten COFOG divisions failed by
        0.002%. The greatest common divisor of the amounts recovers the rounding unit
        without the publisher having to declare it.
        """
        from math import gcd
        vals = []
        for n in nodes:
            v, _ = amount_of(n)
            if isinstance(v, (int, float)) and v:
                scaled = round(abs(v) * 100)
                if scaled:
                    vals.append(scaled)
        if len(vals) < 2:
            return 1
        g = 0
        for v in vals:
            g = gcd(g, v)
        return max(g, 1) / 100

    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]

        # 1. a parent line must equal the sum of its children
        if "BudgetLine" in types_ and node.get("hasPart"):
            parent_val, _ = amount_of(node)
            child_total, missing = 0, False
            for child in node["hasPart"]:
                c = entities.get(child.get("@id"))
                if not c:
                    missing = True
                    break
                cv, _ = amount_of(c)
                if cv is None:
                    missing = True
                    break
                child_total += cv
            if not missing and parent_val is not None:
                # Tolerance is half the rounding unit per figure, across the children
                # and the parent. Anything larger is a real discrepancy.
                unit = reporting_granularity(
                    [node] + [entities[c["@id"]] for c in node["hasPart"]
                              if c.get("@id") in entities])
                tolerance = unit * (len(node["hasPart"]) + 1) / 2
                if abs(child_total - parent_val) > tolerance:
                    errors.append(
                        f"budget line does not equal the sum of its parts: {nid}\n"
                        f"    parent {parent_val:,} but children total {child_total:,} "
                        f"(difference {parent_val - child_total:,}; "
                        f"rounding tolerance {tolerance:,.0f})"
                    )

        # 2. every line must use its budget's currency
        if "BudgetLine" in types_:
            _, cur = amount_of(node)
            b = entities.get((node.get("budget") or {}).get("@id"))
            if b and cur and b.get("currency") and cur != b["currency"]:
                errors.append(
                    f"currency mismatch: {nid}\n"
                    f"    line is {cur} but budget {b['@id']} is {b['currency']}"
                )

    # --- procurement integrity -----------------------------------------------
    # Contract data that does not tie together cannot be audited, and the specific
    # ways it fails to tie together are well known.
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "ContractingProcess" not in types_:
            continue

        awards = {a.get("awardId"): a for a in node.get("award", [])}
        party_ids = {p.get("@id") for p in node.get("party", [])}

        for contract in node.get("contract", []):
            aid = contract.get("awardId")

            # 1. every contract must trace to an award in the same process
            if aid not in awards:
                errors.append(
                    f"contract references an unknown award: {nid}\n"
                    f"    contract {contract.get('contractId')} cites awardId "
                    f"'{aid}', which is not an award in this process"
                )
                continue

            # 2. a contract worth more than its award is an unrecorded variation
            av = (awards[aid].get("value") or {}).get("value")
            cv = (contract.get("value") or {}).get("value")
            if av is not None and cv is not None and cv > av:
                errors.append(
                    f"contract exceeds its award: {nid}\n"
                    f"    contract {contract.get('contractId')} is {cv:,} but award "
                    f"{aid} is {av:,}. Record the variation on the award."
                )

            # 3. paying more than the contract is worth
            pv = (contract.get("amountPaid") or {}).get("value")
            if cv is not None and pv is not None and pv > cv:
                errors.append(
                    f"amount paid exceeds contract value: {nid}\n"
                    f"    contract {contract.get('contractId')} paid {pv:,} "
                    f"against a value of {cv:,}"
                )

        # 4. a supplier must be a declared party, or it cannot be joined to anything
        for award in node.get("award", []):
            for sup in award.get("supplier", []):
                if sup.get("@id") not in party_ids:
                    errors.append(
                        f"supplier is not a declared party: {nid}\n"
                        f"    award {award.get('awardId')} names {sup.get('@id')}, "
                        f"which is absent from this process's party list"
                    )

    # --- shape ---------------------------------------------------------------
    try:
        from jsonschema import Draft202012Validator
        from referencing import Registry, Resource

        # Register every schema under its $id so that relative $refs resolve the
        # way they will once published, not the way the repo happens to be laid out.
        resources = []
        for d in PROFILE_DIRS:
            for f in d.glob("*.schema.json"):
                contents = json.loads(f.read_text())
                resources.append((contents["$id"], Resource.from_contents(contents)))
        registry = Registry().with_resources(resources)

        # An Organization with no `role` is not a contracting party. When a project lists it
        # as a member or funder it is just a named organization, so it is not held to the
        # procurement Party schema (which requires an identifier and a role).
        project_orgs = set()
        for node in entities.values():
            ts = node.get("@type")
            if "Project" in (ts if isinstance(ts, list) else [ts]):
                for key in ("member", "funder", "parentOrganization"):
                    val = node.get(key) or []
                    for ref in (val if isinstance(val, list) else [val]):
                        if isinstance(ref, dict) and ref.get("@id"):
                            project_orgs.add(ref["@id"])

        checked = 0
        formats = format_checker()
        for nid, node in entities.items():
            types = node.get("@type")
            types = types if isinstance(types, list) else [types]
            if types == ["Organization"] and nid in project_orgs and "role" not in node:
                for req in ("@id", "name"):
                    if not node.get(req):
                        errors.append(f"{nid}\n    (root): '{req}' is a required property")
                checked += 1
                continue
            name = next((SCHEMA_FOR[t] for t in types if t in SCHEMA_FOR), None)
            if name == "place.schema.json" and "areaType" not in node:
                # A plain Place is either a statistical area (it declares areaType) or a
                # facility (facility.schema.json lists Place as a type). Without areaType it
                # is a facility. Nothing in a bare Place tells the two apart, so a statistical
                # area that forgot its areaType is caught only when it carries a property
                # that no facility has.
                name = "facility.schema.json"
                area_only = [k for k in AREA_ONLY_PROPERTIES if k in node]
                if area_only:
                    errors.append(
                        f"{nid}\n    (root): a Place without areaType is read as a facility, "
                        f"but it carries {', '.join(area_only)}, which belong to a statistical "
                        f"area; add areaType")
            if not name:
                # Lifecycle schemes and updates are checked by the SHACL shapes, not by a
                # JSON Schema, so they are not worth a note each.
                if not set(types) <= {"Article"}:
                    notes.append(f"no schema mapped for @type {types} ({nid})")
                continue
            # Two profiles define service.schema.json for the same type; the
            # services/ definition is canonical because it is the superset.
            candidates = [d for d in PROFILE_DIRS if (d / name).exists()]
            base = next((d for d in candidates if d.parent.name == "services"), candidates[0])
            schema = json.loads((base / name).read_text())
            # format is annotation-only by default; dates and IRIs matter here.
            v = Draft202012Validator(
                schema,
                registry=registry,
                format_checker=formats,
            )
            for e in sorted(v.iter_errors(node), key=lambda e: list(e.path)):
                loc = "/".join(str(x) for x in e.path) or "(root)"
                errors.append(f"{nid}\n    {loc}: {e.message}")
            checked += 1
        notes.append(f"shape-checked {checked} entities against {len(SCHEMA_FOR)} schemas")
    except ImportError:
        # A check that did not run must not look like one that passed.
        errors.append("shape check SKIPPED - pip install jsonschema referencing")

    # --- alerts ---------------------------------------------------------------
    # A malformed warning is worse than no warning: it either fails to reach people
    # or fails to stop reaching them.
    from datetime import datetime

    def parse_dt(v):
        try:
            return datetime.fromisoformat(str(v))
        except (ValueError, TypeError):
            return None

    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "Alert" not in types_:
            continue

        if node.get("messageType") in ("update", "cancel") \
                and not node.get("references") and not node.get("referencesIdentifier"):
            errors.append(
                f"alert '{node.get('messageType')}' does not say what it supersedes: {nid}\n"
                f"    set references, or referencesIdentifier where the superseded alert is\n"
                f"    outside the published window. Without either, consumers show the old\n"
                f"    and new alert side by side."
            )

        sent = parse_dt(node.get("sent"))
        for info in node.get("alertInfo", []):
            expires = parse_dt(info.get("expires"))
            if sent and expires and expires <= sent:
                errors.append(
                    f"alert expires before it was sent: {nid}\n"
                    f"    sent {node.get('sent')}, expires {info.get('expires')} "
                    f"({info.get('inLanguage')})"
                )

    # --- service request disclosure risk ---------------------------------------
    # The field check above catches reporter-identifying COLUMNS. Real 311 data shows
    # the residual risk is not in fields at all: of 1,000 live Bloomington requests,
    # 736 carried 14 decimal places of latitude alongside a street address, and 13
    # descriptions contained a phone number or an email address written by the public.
    # Neither is a schema violation, so both warn rather than fail.
    COORD_PRECISION_LIMIT = 5          # about a metre; finer locates a household
    CONTACT_IN_TEXT = re.compile(
        r"[\w.+-]+@[\w-]+\.[\w.]+"                    # email
        r"|\b(?:\+?\d[\d ().-]{7,}\d)\b"             # phone-like run of digits
    )
    # A street block range such as "1300 -1400 block" is a run of digits, not a phone number.
    NUMBER_RANGE = re.compile(r"\d{1,5}\s*-\s*\d{1,5}")

    def _decimals(v):
        s = str(v)
        return len(s.split(".")[1]) if "." in s else 0

    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "ServiceRequest" not in types_:
            continue

        geo = node.get("geo") or {}
        street = (node.get("address") or {}).get("streetAddress")
        if geo.get("latitude") is not None and street:
            dp = max(_decimals(geo.get("latitude")), _decimals(geo.get("longitude")))
            if dp > COORD_PRECISION_LIMIT:
                warnings.append(
                    f"{nid}: {dp} decimal places of coordinate alongside a street address\n"
                    f"    that locates a household rather than an incident; "
                    f"{COORD_PRECISION_LIMIT} places is about a metre")

        desc = node.get("description") or ""
        if any(not NUMBER_RANGE.fullmatch(m.group(0)) for m in CONTACT_IN_TEXT.finditer(desc)):
            warnings.append(
                f"{nid}: description appears to contain a phone number or email address\n"
                f"    free text is written by the public and is not covered by the field\n"
                f"    check; review before publishing")

    # --- service request status history ---------------------------------------
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "ServiceRequest" not in types_:
            continue

        history = node.get("statusHistory") or []
        dates = [parse_dt(h.get("date")) for h in history]
        if any(d is None for d in dates):
            pass
        elif dates != sorted(dates):
            errors.append(
                f"status history is not in chronological order: {nid}"
            )
        if history and history[-1].get("requestStatus") != node.get("requestStatus"):
            errors.append(
                f"status history disagrees with current status: {nid}\n"
                f"    request is '{node.get('requestStatus')}' but history ends at "
                f"'{history[-1].get('requestStatus')}'"
            )
        if node.get("requestStatus") == "duplicate" and not node.get("duplicateOf"):
            errors.append(
                f"request marked duplicate without saying of what: {nid}\n"
                f"    set duplicateOf; a status note naming the other request cannot be followed"
            )

    # --- statistics --------------------------------------------------------------
    # observationPeriod is an ISO 8601 interval ("2020/2024"). The pattern is checked by the
    # JSON Schema; the order of its two ends is not something a pattern can say.
    for nid, node in entities.items():
        ts = node.get("@type")
        if "Observation" not in (ts if isinstance(ts, list) else [ts]):
            continue
        period = node.get("observationPeriod")
        if isinstance(period, str) and "/" in period:
            start, end = period.split("/", 1)
            pad = lambda d: (d.split("-") + ["00", "00"])[:3]
            if end and pad(end) < pad(start):
                errors.append(
                    f"observation period ends before it starts: {nid}\n"
                    f"    observationPeriod {period}")

    # --- boundaries and geometry -----------------------------------------------
    INLINE_VERTEX_WARN = 500

    def count_vertices(coords):
        if not isinstance(coords, list):
            return 0
        if coords and all(isinstance(x, (int, float)) for x in coords):
            return 1
        return sum(count_vertices(c) for c in coords)

    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "Boundary" not in types_:
            continue

        vf = parse_dt(node.get("validFrom"))
        vu = parse_dt(node.get("validUntil"))
        if vf and vu and vu < vf:
            errors.append(
                f"boundary ceases before it takes effect: {nid}\n"
                f"    validFrom {node.get('validFrom')}, validUntil {node.get('validUntil')}")

        sup = entities.get((node.get("supersedes") or {}).get("@id"))
        if sup:
            sup_from = parse_dt(sup.get("validFrom"))
            if vf and sup_from and sup_from > vf:
                errors.append(
                    f"boundary supersedes one that took effect later: {nid}\n"
                    f"    this from {node.get('validFrom')}, superseded from {sup.get('validFrom')}")
            if (sup.get("boundaryOf") or {}).get("@id") != (node.get("boundaryOf") or {}).get("@id"):
                errors.append(
                    f"boundary supersedes the boundary of a different area: {nid}")

        g = node.get("geometry") or {}
        # A generalised rendering is not the legal boundary, so it must not also claim to
        # be authoritative - that combination tells a consumer two contradictory things.
        if g.get("simplified") and node.get("authoritative"):
            errors.append(
                f"boundary is both simplified and authoritative: {nid}\n"
                f"    a generalised rendering is not the legal boundary; using one to decide\n"
                f"    whether an address falls inside gives wrong answers at the edges")

        # Inline size is a publishing judgement, not a correctness error, so it warns.
        n = g.get("vertexCount") or count_vertices(g.get("coordinates"))
        if g.get("coordinates") and n > INLINE_VERTEX_WARN:
            warnings.append(
                f"inline geometry has ~{n:,} vertices ({nid}); consider contentUrl above "
                f"{INLINE_VERTEX_WARN:,}")

    # --- elections ---------------------------------------------------------------
    # Election returns that do not add up are the classic sign of a transcription
    # error, and every vote share published from them is wrong. This is arithmetic,
    # not interpretation.
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "Contest" not in types_:
            continue

        valid = node.get("validVotes")
        invalid = node.get("invalidVotes")
        total = node.get("totalVotes")

        counted = [c.get("voteCount") for c in node.get("candidacy", [])
                   if c.get("candidacyResult") not in ("withdrawn", "disqualified")]
        counted += [o.get("voteCount") for o in node.get("ballotOption", [])]
        counted = [v for v in counted if isinstance(v, int)]

        if counted and valid is not None and sum(counted) != valid:
            errors.append(
                f"contest votes do not sum to validVotes: {nid}\n"
                f"    entries total {sum(counted):,} but validVotes is {valid:,} "
                f"(difference {valid - sum(counted):,})")

        if valid is not None and invalid is not None and total is not None \
                and valid + invalid != total:
            errors.append(
                f"valid + invalid does not equal totalVotes: {nid}\n"
                f"    {valid:,} + {invalid:,} = {valid + invalid:,}, but totalVotes is {total:,}")

        # A contest for an office must say which office.
        if node.get("contestType") == "office" and not node.get("post"):
            errors.append(
                f"office contest does not say which post it fills: {nid}\n"
                f"    set post; without it an election cannot be joined to the office it filled")

        if node.get("contestType") == "ballotMeasure" and node.get("candidacy"):
            errors.append(
                f"ballot measure carries candidacies: {nid}\n"
                f"    a proposition has ballotOption, not candidates")

        elected = [c for c in node.get("candidacy", [])
                   if c.get("candidacyResult") == "elected"]
        seats = node.get("seatsToFill")
        if seats and len(elected) > seats:
            errors.append(
                f"more candidates elected than seats available: {nid}\n"
                f"    {len(elected)} elected for {seats} seat(s)")

    # --- permits ---------------------------------------------------------------
    # Permit dates are the basis of every processing-time statistic drawn from this
    # data, so an impossible sequence is worth failing on rather than averaging over.
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "GovernmentPermit" not in types_:
            continue

        applied = parse_dt(node.get("applicationDate"))
        decided = parse_dt(node.get("decisionDate"))
        completed = parse_dt(node.get("completionDate"))
        valid_from = parse_dt(node.get("validFrom"))
        valid_until = parse_dt(node.get("validUntil"))

        if applied and decided and decided < applied:
            errors.append(
                f"permit decided before it was applied for: {nid}\n"
                f"    applied {node.get('applicationDate')}, "
                f"decided {node.get('decisionDate')}")
        if decided and completed and completed < decided:
            errors.append(
                f"permit completed before it was decided: {nid}\n"
                f"    decided {node.get('decisionDate')}, "
                f"completed {node.get('completionDate')}")
        if valid_from and valid_until and valid_until < valid_from:
            errors.append(
                f"permit expires before it becomes valid: {nid}")
        if node.get("permitStatus") in ("issued", "completed") and not decided:
            # Distinguish a record that asserts a completion while hiding when from one
            # that asserts nothing. Real Seattle data carries a permit marked Completed
            # with all four dates null - an undated historical record, not a claim that
            # contradicts itself. Partial dating is the error; no dating is a warning.
            if applied or completed:
                errors.append(
                    f"permit is {node.get('permitStatus')} but carries no decisionDate: {nid}\n"
                    f"    it has other lifecycle dates, so the decision date is missing rather\n"
                    f"    than unrecorded, and processing time cannot be derived")
            else:
                warnings.append(
                    f"{nid}: permit is {node.get('permitStatus')} with no lifecycle dates at "
                    f"all; processing time cannot be derived")

    # --- projects ----------------------------------------------------------------
    # Dates drive the timelines applications derive from this data, so an impossible
    # sequence fails. Missing optional data does not: a minimal project is valid.
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "Project" in types_:
            start = parse_dt(node.get("startDate"))
            expected = parse_dt(node.get("expectedEndDate"))
            end = parse_dt(node.get("endDate"))
            if start and end and end < start:
                errors.append(
                    f"project ended before it started: {nid}\n"
                    f"    started {node.get('startDate')}, ended {node.get('endDate')}")
            if start and expected and expected < start:
                errors.append(
                    f"project is expected to end before it started: {nid}\n"
                    f"    started {node.get('startDate')}, "
                    f"expected end {node.get('expectedEndDate')}")
            if node.get("status") in ("completed", "cancelled") and not end:
                warnings.append(
                    f"{nid}: project is {node.get('status')} but has no endDate")
        if "Milestone" in types_:
            status = node.get("status")
            if node.get("dateMet") and status in ("scheduled", "notMet"):
                errors.append(
                    f"milestone has dateMet but is {status}: {nid}\n"
                    f"    a milestone with a date it was met is met or partiallyMet")
            if status == "met" and not node.get("dateMet"):
                warnings.append(f"{nid}: milestone is met but has no dateMet")

    # --- discovery manifest ---------------------------------------------------
    # The manifest is the routing table. A duplicate or misplaced entry makes a
    # publisher's data undiscoverable in a way nothing else surfaces.
    for nid, node in entities.items():
        types_ = node.get("@type")
        types_ = types_ if isinstance(types_, list) else [types_]
        if "PublisherManifest" not in types_:
            continue

        if "/.well-known/schemaGov.json" not in nid:
            errors.append(
                f"manifest is not at its conventional location: {nid}\n"
                f"    serve it at /.well-known/schemaGov.json (RFC 8615), or consumers "
                f"cannot find it without being told the URL"
            )

        seen = {}
        for ep in node.get("profileEndpoint", []):
            prof = ep.get("profile")
            if prof in seen:
                errors.append(
                    f"manifest declares '{prof}' twice: {nid}\n"
                    f"    {seen[prof]} and {ep.get('url')} - a routing table needs one "
                    f"entry per profile"
                )
            seen[prof] = ep.get("url")

    # --- organization hierarchy ----------------------------------------------
    # parentOrganization is the canonical direction. subOrganization and department are
    # derived views of the same relationship, so they must agree with it, or the two
    # directions drift apart and a consumer cannot tell which to believe.
    def _ts(node):
        v = node.get("@type")
        return set(v if isinstance(v, list) else [v])

    org_nodes = {i: n for i, n in entities.items() if "GovernmentOrganization" in _ts(n)}

    def _ref(v):
        return v.get("@id") if isinstance(v, dict) else None

    for oid, o in org_nodes.items():
        pid = _ref(o.get("parentOrganization"))
        if pid:
            parent = entities.get(pid)
            if parent is not None and "GovernmentOrganization" not in _ts(parent):
                errors.append(
                    f"parentOrganization is not an organization: {oid}\n"
                    f"    {pid} is typed {sorted(_ts(parent))}; a jurisdiction is a place, not a parent body"
                )
            if o.get("organizationClassification") == "government":
                errors.append(
                    f"a 'government' is the root of its tree and has no parent: {oid}\n"
                    f"    parentOrganization is {pid}"
                )
        for key in ("subOrganization", "department"):
            for child in o.get(key) or []:
                cid = _ref(child)
                c = org_nodes.get(cid)
                if c is None:
                    continue
                cpid = _ref(c.get("parentOrganization"))
                if cpid and cpid != oid:
                    errors.append(
                        f"hierarchy disagrees: {oid} lists {cid} under {key}\n"
                        f"    but {cid} names {cpid} as its parentOrganization"
                    )
                elif not cpid:
                    warnings.append(
                        f"{cid} is listed under {key} of {oid} but declares no parentOrganization"
                    )

    for oid in org_nodes:
        seen, cur = {oid}, _ref(org_nodes[oid].get("parentOrganization"))
        while cur and cur in org_nodes:
            if cur in seen:
                errors.append(f"parentOrganization cycle through {oid}")
                break
            seen.add(cur)
            cur = _ref(org_nodes[cur].get("parentOrganization"))

    # --- fees -------------------------------------------------------------------
    # A range that runs backwards matches nothing, and a fee that is a percentage of itself
    # has no amount. Neither is visible to the schema, which sees one value at a time.
    def backwards(node, low, high):
        a, b = node.get(low), node.get(high)
        same = isinstance(a, str) and isinstance(b, str)
        numbers = isinstance(a, (int, float)) and isinstance(b, (int, float))
        return (same or numbers) and a > b

    fee_nodes = {i: n for i, n in entities.items() if "Fee" in _ts(n)}
    percentage_of = {}

    def check_price(fid, price):
        if not isinstance(price, dict):
            return
        for node, low, high in (
            (price, "validFrom", "validThrough"),
            (price, "minPrice", "maxPrice"),
            (price.get("eligibleTransactionVolume") or {}, "minPrice", "maxPrice"),
            (price.get("eligibleQuantity") or {}, "minValue", "maxValue"),
        ):
            if isinstance(node, dict) and backwards(node, low, high):
                errors.append(
                    f"fee has a range that runs backwards: {fid}\n"
                    f"    {low} is {node[low]} and {high} is {node[high]}")
        percentage_of.setdefault(fid, set()).update(
            _ref(f) for f in price.get("percentageOf") or [])
        for part in price.get("priceComponent") or []:
            check_price(fid, part)

    for fid, n in fee_nodes.items():
        for price in n.get("priceSpecification") or []:
            check_price(fid, price)

    for fid in fee_nodes:
        seen, todo = set(), list(percentage_of.get(fid, ()))
        while todo:
            cur = todo.pop()
            if cur == fid:
                errors.append(
                    f"fee is a percentage of itself: {fid}\n"
                    f"    follow percentageOf and it comes back to this fee, so no amount can "
                    f"be worked out")
                break
            if cur not in seen:
                seen.add(cur)
                todo.extend(percentage_of.get(cur, ()))

    for nid, n in entities.items():
        if "FeeSchedule" in _ts(n) and backwards(n, "validFrom", "validThrough"):
            errors.append(
                f"fee schedule ends before it starts: {nid}\n"
                f"    from {n['validFrom']} through {n['validThrough']}")
        cost = n.get("cost")
        if "GovernmentService" in _ts(n) and isinstance(cost, dict) and cost.get("scheduledFee"):
            if "amount" in cost or cost.get("free") is True:
                errors.append(
                    f"service states its cost twice: {nid}\n"
                    f"    cost has scheduledFee and also {'amount' if 'amount' in cost else 'free: true'}; "
                    f"the two will drift apart")

    # --- legislation hierarchy -----------------------------------------------
    # isPartOf is the canonical direction; hasPart is the derived view and must agree with
    # it. A part may omit legislationJurisdiction and inherit it from its parent, so every
    # chain has to reach a node that declares one - or a provision has no jurisdiction at all.
    leg_nodes = {i: n for i, n in entities.items() if "Legislation" in _ts(n)}

    for lid, n in leg_nodes.items():
        pid = _ref(n.get("isPartOf"))
        if pid:
            parent = entities.get(pid)
            if parent is not None and "Legislation" not in _ts(parent):
                errors.append(
                    f"isPartOf is not legislation: {lid}\n"
                    f"    {pid} is typed {sorted(_ts(parent))}"
                )
        for child in n.get("hasPart") or []:
            c = leg_nodes.get(_ref(child))
            if c is None:
                continue
            cpid = _ref(c.get("isPartOf"))
            if cpid and cpid != lid:
                errors.append(
                    f"hierarchy disagrees: {lid} lists {_ref(child)} under hasPart\n"
                    f"    but {_ref(child)} names {cpid} as its isPartOf"
                )

    for lid in leg_nodes:
        seen, cur = {lid}, lid
        while True:
            node = leg_nodes.get(cur)
            if node is None:
                break
            if node.get("legislationJurisdiction"):
                break
            nxt = _ref(node.get("isPartOf"))
            if not nxt:
                break  # the shape check reports a top-level work with no jurisdiction
            if nxt in seen:
                errors.append(f"isPartOf cycle through {lid}")
                break
            seen.add(nxt)
            cur = nxt

    for lid, n in leg_nodes.items():
        applic, adopted = n.get("legislationDateOfApplicability"), n.get("legislationDate")
        # Dates may be partial (YYYY, YYYY-MM): compare only to the precision both give.
        width = min(len(str(applic or "")), len(str(adopted or "")))
        if applic and adopted and str(applic)[:width] < str(adopted)[:width]:
            warnings.append(
                f"effective before adopted: {lid}\n"
                f"    legislationDateOfApplicability {applic} is earlier than legislationDate {adopted} "
                f"(legitimate for a retroactive text, so a warning)"
            )

    # --- conformance levels ---------------------------------------------------
    # SPEC section 4 defines three levels; documents declare one with conformanceLevel.
    # An unverified claim is worse than no claim, so every declaration is checked.
    JURISDICTION_TYPES = {"AdministrativeArea", "Country", "State", "City"}

    def types_of(node):
        v = node.get("@type")
        return set(v if isinstance(v, list) else [v])

    claims = [
        (nid, lvl)
        for nid, node in entities.items()
        for lvl in (node.get("conformanceLevel") or [])
    ]

    if claims:
        jurisdictions = [n for n in entities.values() if types_of(n) & JURISDICTION_TYPES]
        orgs = [n for n in entities.values() if "GovernmentOrganization" in types_of(n)]
        conflated = [
            n["@id"] for n in entities.values()
            if "GovernmentOrganization" in types_of(n) and types_of(n) & JURISDICTION_TYPES
        ]
        unidentified = [
            n["@id"] for n in jurisdictions + orgs if not n.get("identifier")
        ]

        core_failures = []
        if not jurisdictions:
            core_failures.append("no Jurisdiction present")
        if not orgs:
            core_failures.append("no GovernmentOrganization present")
        for c in conflated:
            core_failures.append(f"{c} is typed as both a Jurisdiction and an Organization")
        for u in unidentified:
            core_failures.append(f"{u} carries no identifier")

        # errors accumulated so far are the Standard criterion
        pre_conformance_errors = len(errors)

        for nid, lvl in claims:
            if lvl not in ("core", "standard", "extended"):
                errors.append(f"unknown conformance level '{lvl}' claimed by {nid}")
                continue
            for f in core_failures:
                errors.append(f"conformance: {nid} claims '{lvl}' but Core is not met\n    {f}")
            if lvl in ("standard", "extended") and pre_conformance_errors:
                errors.append(
                    f"conformance: {nid} claims '{lvl}', which requires a clean document set\n"
                    f"    {pre_conformance_errors} error(s) above must be resolved first"
                )
            if lvl in ("standard", "extended"):
                # Requirements enforced at Standard rather than in the schema, so that
                # real-world data can still be represented at Core.
                for oid, o in entities.items():
                    ot = o.get("@type")
                    ot = ot if isinstance(ot, list) else [ot]
                    if "GovernmentOrganization" in ot and not o.get("areaServed"):
                        errors.append(
                            f"conformance: {nid} claims '{lvl}' but {oid}\n"
                            f"    has no areaServed. Standard requires every organization to be "
                            f"placed in the territorial hierarchy."
                        )
                    if "GovernmentService" in ot and not o.get("serviceStatus"):
                        errors.append(
                            f"conformance: {nid} claims '{lvl}' but {oid}\n"
                            f"    has no serviceStatus. Standard requires it: a service listing "
                            f"that cannot say whether the service still exists is of limited use."
                        )
                    if "Fee" in ot:
                        # A living schedule rarely dates each price, so the schedule's own
                        # date is enough.
                        dated = any(
                            (entities.get(_ref(s)) or {}).get(k)
                            for s in o.get("isPartOf") or [] for k in ("validFrom", "dateModified"))
                        if not dated and not all(
                                p.get("validFrom") for p in o.get("priceSpecification") or []):
                            errors.append(
                                f"conformance: {nid} claims '{lvl}' but {oid}\n"
                                f"    has a price with no validFrom and no dated FeeSchedule. "
                                f"Standard requires one, so a reader can tell if the price is "
                                f"current."
                            )
                    if "ContractingProcess" in ot:
                        tn = o.get("tender") or {}
                        if tn and not tn.get("procurementMethod"):
                            errors.append(
                                f"conformance: {nid} claims '{lvl}' but {oid}\n"
                                f"    has a tender with no procurementMethod. Standard requires it, "
                                f"so that non-competitive awards remain visible."
                            )
            if lvl == "extended":
                node = entities[nid]
                if not (node.get("distribution") or node.get("sourceDataset")):
                    errors.append(
                        f"conformance: {nid} claims 'extended' but provides no machine-readable\n"
                        f"    link to its source standard (distribution or sourceDataset)"
                    )

    # --- report --------------------------------------------------------------
    print(f"schemaGov validate: {len(paths)} file(s), {len(entities)} entities, "
          f"{len(refs)} cross-references")
    if claims:
        shown = ", ".join(sorted({lvl for _, lvl in claims}))
        print(f"  note: conformance claimed ({len(claims)} declaration(s)): {shown}")
    for n in notes:
        print(f"  note: {n}")
    if warnings:
        print(f"\n{len(warnings)} warning(s):")
        for w in warnings:
            print(f"  - {w}")
    if errors:
        print(f"\n{len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nOK - all references resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
