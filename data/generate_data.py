"""Generate synthetic investment-banking data for the Neo4j demo.

Produces a single connected graph that serves both use cases:

  UC1 - Ownership, Influence & Relationship Intelligence
        Sponsors -> Funds -> Companies, co-investment vehicles, cross-holdings,
        non-ownership influence, shared directors. Sponsors are seeded into
        "ecosystems" so that community detection has something real to find.

  UC2 - Cross-Border Enterprise, Segment & Exposure View
        Companies map to Legal Entities incorporated across jurisdictions,
        grouped into Enterprises (client groups), classified by overlapping
        Segments, carrying Facilities (exposure) and inter-entity Guarantees.

All data is fake. Output is written as CSV files into the same folder so the
files can be loaded either via scripts/load_to_aura.py or LOAD CSV.
"""

from __future__ import annotations

import csv
import os
import random

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover - helpful message
    raise SystemExit(
        "Faker is required. Install dependencies first: pip install -r requirements.txt"
    ) from exc

SEED = 42
random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

COUNTRIES = [
    ("ZA", "South Africa", "Africa"),
    ("GB", "United Kingdom", "Europe"),
    ("US", "United States", "Americas"),
    ("KY", "Cayman Islands", "Americas"),
    ("LU", "Luxembourg", "Europe"),
    ("MU", "Mauritius", "Africa"),
    ("AE", "United Arab Emirates", "Middle East"),
    ("SG", "Singapore", "Asia"),
    ("NG", "Nigeria", "Africa"),
    ("KE", "Kenya", "Africa"),
    ("DE", "Germany", "Europe"),
    ("HK", "Hong Kong", "Asia"),
]

SECTORS = [
    "Mining & Metals", "Energy", "Financial Services", "Telecommunications",
    "Consumer & Retail", "Healthcare", "Infrastructure", "Real Estate",
    "Industrials", "Technology", "Agriculture", "Transport & Logistics",
]

SPONSOR_TYPES = ["PE Firm", "Sovereign Wealth Fund", "Family Office",
                 "Strategic Investor", "Infrastructure Fund"]

FUND_STRATEGIES = ["Buyout", "Growth", "Infrastructure", "Credit",
                   "Real Assets", "Venture"]

INFLUENCE_TYPES = ["Board Representation", "Advisory Mandate",
                   "Strategic Alliance", "Anchor Investor", "Lender Relationship"]

FACILITY_TYPES = ["Term Loan", "Revolving Credit Facility", "Bond",
                  "Trade Finance", "Derivative/Hedging", "Bridge Loan"]

CURRENCIES = ["USD", "EUR", "GBP", "ZAR"]

SEGMENT_DEFS = [
    # (name, segment_type)
    ("Sub-Saharan Africa", "Region"),
    ("Europe", "Region"),
    ("Americas", "Region"),
    ("Asia Pacific", "Region"),
    ("Middle East", "Region"),
    ("Leveraged Finance", "BusinessUnit"),
    ("Corporate Banking", "BusinessUnit"),
    ("Global Markets", "BusinessUnit"),
    ("Infrastructure Finance", "BusinessUnit"),
    ("Strategic Coverage", "ClientGrouping"),
    ("Financial Sponsors", "ClientGrouping"),
    ("Diversified Conglomerates", "ClientGrouping"),
]

REGION_TO_SEGMENT = {
    "Africa": "Sub-Saharan Africa",
    "Europe": "Europe",
    "Americas": "Americas",
    "Asia": "Asia Pacific",
    "Middle East": "Middle East",
}

# ---------------------------------------------------------------------------
# Scale
# ---------------------------------------------------------------------------

N_ECOSYSTEMS = 5          # sponsor ecosystems -> expected communities in UC1
SPONSORS_PER_ECO = 5      # 25 sponsors total
FUNDS_PER_SPONSOR = (1, 3)
N_COMPANIES = 120
N_PERSONS = 60
N_VEHICLES = 15
N_ENTERPRISES = 8
N_FACILITIES = 200


def lei() -> str:
    """A fake 20-char LEI-like identifier."""
    return "".join(random.choices("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=20))


def write_csv(name: str, header: list[str], rows: list[list]) -> None:
    path = os.path.join(HERE, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"  wrote {name:32s} {len(rows):5d} rows")


def main() -> None:
    print("Generating synthetic investment-banking data...")

    # --- Sponsors grouped into ecosystems -------------------------------
    sponsors = []
    sponsor_eco = {}
    for eco in range(N_ECOSYSTEMS):
        for _ in range(SPONSORS_PER_ECO):
            sid = f"SP{len(sponsors)+1:03d}"
            sponsors.append([
                sid,
                fake.company() + " Capital",
                random.choice(SPONSOR_TYPES),
                random.choice(COUNTRIES)[0],
                round(random.uniform(0.5, 80.0), 1),  # AUM in $bn
                eco,
            ])
            sponsor_eco[sid] = eco
    write_csv("sponsors.csv",
              ["id", "name", "type", "country", "aum_bn", "ecosystem"],
              sponsors)

    # --- Funds (managed by a sponsor) -----------------------------------
    funds = []
    rel_manages = []
    for s in sponsors:
        sid = s[0]
        for _ in range(random.randint(*FUNDS_PER_SPONSOR)):
            fid = f"FU{len(funds)+1:03d}"
            funds.append([
                fid,
                f"{fake.last_name()} {random.choice(['Partners', 'Holdings', 'Fund'])} {random.choice(['I','II','III','IV'])}",
                random.randint(2009, 2024),
                random.choice(FUND_STRATEGIES),
            ])
            rel_manages.append([sid, fid])
    write_csv("funds.csv", ["id", "name", "vintage", "strategy"], funds)
    write_csv("rel_manages.csv", ["sponsor_id", "fund_id"], rel_manages)

    # --- Companies ------------------------------------------------------
    companies = []
    for i in range(N_COMPANIES):
        cid = f"CO{i+1:03d}"
        country = random.choice(COUNTRIES)
        companies.append([
            cid,
            fake.company(),
            random.choice(SECTORS),
            country[0],
        ])
    write_csv("companies.csv", ["id", "name", "sector", "country"], companies)
    company_ids = [c[0] for c in companies]
    company_country = {c[0]: c[3] for c in companies}

    # --- Fund -> Company ownership (ecosystem-biased for clusters) ------
    # Companies are loosely assigned to an ecosystem so sponsors in the same
    # ecosystem tend to own overlapping companies (clusters for Louvain).
    company_eco = {cid: random.randrange(N_ECOSYSTEMS) for cid in company_ids}
    eco_companies = {e: [c for c in company_ids if company_eco[c] == e]
                     for e in range(N_ECOSYSTEMS)}

    rel_fund_owns = []
    seen_owns = set()
    fund_sponsor = {m[1]: m[0] for m in rel_manages}
    for fid, sid in fund_sponsor.items():
        eco = sponsor_eco[sid]
        pool = eco_companies[eco] or company_ids
        targets = random.sample(pool, k=min(len(pool), random.randint(2, 5)))
        for cid in targets:
            key = (fid, cid)
            if key in seen_owns:
                continue
            seen_owns.add(key)
            rel_fund_owns.append([fid, cid, round(random.uniform(5, 80), 1)])
    write_csv("rel_fund_owns.csv", ["fund_id", "company_id", "pct"], rel_fund_owns)

    # --- Co-investment vehicles -----------------------------------------
    vehicles = []
    rel_participates = []
    rel_vehicle_holds = []
    for i in range(N_VEHICLES):
        vid = f"VH{i+1:03d}"
        jur = random.choice(["KY", "LU", "MU", "SG"])
        vehicles.append([vid, f"{fake.last_name()} Co-Invest SPV {i+1}", "Co-Investment Vehicle", jur])
        eco = random.randrange(N_ECOSYSTEMS)
        eco_sponsors = [s[0] for s in sponsors if s[5] == eco]
        participants = random.sample(eco_sponsors, k=min(len(eco_sponsors), random.randint(2, 4)))
        for sid in participants:
            rel_participates.append([sid, vid])
        for cid in random.sample(eco_companies[eco] or company_ids,
                                 k=min(3, len(eco_companies[eco] or company_ids))):
            rel_vehicle_holds.append([vid, cid, round(random.uniform(5, 40), 1)])
    write_csv("vehicles.csv", ["id", "name", "type", "jurisdiction"], vehicles)
    write_csv("rel_participates.csv", ["sponsor_id", "vehicle_id"], rel_participates)
    write_csv("rel_vehicle_holds.csv", ["vehicle_id", "company_id", "pct"], rel_vehicle_holds)

    # --- Co-investment (sponsor <-> sponsor) within ecosystems ----------
    rel_coinvests = []
    seen_pairs = set()
    for eco in range(N_ECOSYSTEMS):
        eco_sponsors = [s[0] for s in sponsors if s[5] == eco]
        for a in eco_sponsors:
            for b in random.sample(eco_sponsors, k=min(2, len(eco_sponsors))):
                if a == b:
                    continue
                pair = tuple(sorted((a, b)))
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                rel_coinvests.append([pair[0], pair[1], random.randint(1, 6)])
    # a few cross-ecosystem links (non-obvious connections)
    for _ in range(6):
        a, b = random.sample([s[0] for s in sponsors], 2)
        pair = tuple(sorted((a, b)))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        rel_coinvests.append([pair[0], pair[1], random.randint(1, 3)])
    write_csv("rel_coinvests.csv", ["sponsor_a", "sponsor_b", "deals"], rel_coinvests)

    # --- Non-ownership influence (sponsor -> company) -------------------
    rel_influences = []
    for sid in [s[0] for s in sponsors]:
        for cid in random.sample(company_ids, k=random.randint(0, 3)):
            rel_influences.append([sid, cid, random.choice(INFLUENCE_TYPES)])
    write_csv("rel_influences.csv", ["sponsor_id", "company_id", "influence_type"],
              rel_influences)

    # --- Company cross-holdings (company -> company) --------------------
    rel_company_owns = []
    seen_co = set()
    for _ in range(50):
        a, b = random.sample(company_ids, 2)
        if (a, b) in seen_co or (b, a) in seen_co:
            continue
        seen_co.add((a, b))
        rel_company_owns.append([a, b, round(random.uniform(5, 51), 1)])
    write_csv("rel_company_owns.csv", ["parent_company_id", "child_company_id", "pct"],
              rel_company_owns)

    # --- Persons & directorships (shared directors => inferred links) ---
    persons = []
    for i in range(N_PERSONS):
        persons.append([f"PE{i+1:03d}", fake.name(),
                        random.choice(["Director", "Chairperson", "Principal",
                                       "Managing Partner", "NED"])])
    write_csv("persons.csv", ["id", "name", "role"], persons)
    rel_director = []
    seen_dir = set()
    for pid, *_ in persons:
        for cid in random.sample(company_ids, k=random.randint(1, 4)):
            if (pid, cid) in seen_dir:
                continue
            seen_dir.add((pid, cid))
            rel_director.append([pid, cid])
    write_csv("rel_director.csv", ["person_id", "company_id"], rel_director)

    # --- Countries ------------------------------------------------------
    write_csv("countries.csv", ["code", "name", "region"], [list(c) for c in COUNTRIES])

    # --- Segments -------------------------------------------------------
    segments = [[f"SG{i+1:03d}", name, stype] for i, (name, stype) in enumerate(SEGMENT_DEFS)]
    write_csv("segments.csv", ["id", "name", "segment_type"], segments)
    segment_by_name = {name: f"SG{i+1:03d}" for i, (name, _) in enumerate(SEGMENT_DEFS)}
    business_units = [s[0] for s in segments if s[2] == "BusinessUnit"]
    groupings = [s[0] for s in segments if s[2] == "ClientGrouping"]

    # --- Enterprises (client groups) ------------------------------------
    enterprises = [[f"EN{i+1:03d}", f"{fake.last_name()} Group"] for i in range(N_ENTERPRISES)]
    write_csv("enterprises.csv", ["id", "name"], enterprises)
    enterprise_ids = [e[0] for e in enterprises]

    # --- Legal entities (each company -> 1..3 LEs across jurisdictions) -
    legal_entities = []
    rel_company_le = []
    rel_incorporated = []
    rel_part_of = []
    rel_classified = []
    company_enterprise = {}
    le_for_company = {}

    for cid in company_ids:
        # assign company to an enterprise (client group)
        ent = random.choice(enterprise_ids)
        company_enterprise[cid] = ent
        n_le = random.randint(1, 3)
        home = company_country[cid]
        le_list = []
        used_countries = set()
        for j in range(n_le):
            le_id = f"LE{len(legal_entities)+1:04d}"
            if j == 0:
                ctry = home
            else:
                ctry = random.choice([c[0] for c in COUNTRIES])
            used_countries.add(ctry)
            legal_entities.append([
                le_id,
                f"{cid} Holdings {ctry}",
                lei(),
                "Operating" if j == 0 else random.choice(["Holding", "Finance", "SPV"]),
            ])
            le_list.append(le_id)
            rel_company_le.append([cid, le_id])
            rel_incorporated.append([le_id, ctry])
            rel_part_of.append([le_id, ent])
            # classify by region segment
            region = next(c[2] for c in COUNTRIES if c[0] == ctry)
            rel_classified.append([le_id, segment_by_name[REGION_TO_SEGMENT[region]]])
            # classify by a business unit and possibly a grouping (overlapping views)
            rel_classified.append([le_id, random.choice(business_units)])
            if random.random() < 0.5:
                rel_classified.append([le_id, random.choice(groupings)])
        le_for_company[cid] = le_list

    write_csv("legal_entities.csv", ["id", "name", "lei", "entity_type"], legal_entities)
    write_csv("rel_company_le.csv", ["company_id", "legal_entity_id"], rel_company_le)
    write_csv("rel_incorporated.csv", ["legal_entity_id", "country_code"], rel_incorporated)
    write_csv("rel_part_of.csv", ["legal_entity_id", "enterprise_id"], rel_part_of)
    write_csv("rel_classified.csv", ["legal_entity_id", "segment_id"], rel_classified)

    le_ids = [le[0] for le in legal_entities]

    # --- Parent-of hierarchy across legal entities ----------------------
    # Within an enterprise, build a small cross-border tree.
    rel_parent_of = []
    ent_to_les = {}
    for r in rel_part_of:
        ent_to_les.setdefault(r[1], []).append(r[0])
    for ent, les in ent_to_les.items():
        if len(les) < 2:
            continue
        random.shuffle(les)
        root = les[0]
        for child in les[1:]:
            # attach to root or to an already-placed entity (chain/tree)
            parent = root if random.random() < 0.6 else random.choice(les[:max(1, les.index(child))])
            if parent != child:
                rel_parent_of.append([parent, child])
    write_csv("rel_parent_of.csv", ["parent_le_id", "child_le_id"], rel_parent_of)

    # --- Facilities & exposure ------------------------------------------
    facilities = []
    rel_has_exposure = []
    for i in range(N_FACILITIES):
        fac_id = f"FAC{i+1:04d}"
        facilities.append([
            fac_id,
            random.choice(FACILITY_TYPES),
            random.randint(5, 750),  # $m
            random.choice(CURRENCIES),
        ])
        le_id = random.choice(le_ids)
        rel_has_exposure.append([le_id, fac_id])
    write_csv("facilities.csv", ["id", "type", "amount_m", "currency"], facilities)
    write_csv("rel_has_exposure.csv", ["legal_entity_id", "facility_id"], rel_has_exposure)

    # --- Guarantees (exposure pathways across entities) -----------------
    rel_guarantees = []
    seen_g = set()
    for _ in range(70):
        a, b = random.sample(le_ids, 2)
        if (a, b) in seen_g:
            continue
        seen_g.add((a, b))
        rel_guarantees.append([a, b, round(random.uniform(10, 500), 1)])
    write_csv("rel_guarantees.csv", ["guarantor_le_id", "beneficiary_le_id", "amount_m"],
              rel_guarantees)

    print("Done. CSVs written to", HERE)


if __name__ == "__main__":
    main()
