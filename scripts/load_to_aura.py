"""Load the synthetic CSVs into Neo4j Aura DS and run the Graph Data Science
AI lens. Reads connection details from the project .env file.

Usage:
    python scripts/load_to_aura.py            # load data + run AI lens
    python scripts/load_to_aura.py --no-gds   # load data only
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

load_dotenv(ROOT / ".env")

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

if not all([URI, USER, PASSWORD]):
    sys.exit("Missing NEO4J_URI / NEO4J_USERNAME / NEO4J_PASSWORD in .env")

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))


def run(query: str, **params):
    return driver.execute_query(query, database_=DATABASE, **params)


def rows(name: str) -> list[dict]:
    with open(DATA / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------------

def create_constraints() -> None:
    text = (ROOT / "cypher" / "01_constraints.cypher").read_text()
    for stmt in [s.strip() for s in text.split(";") if s.strip() and not s.strip().startswith("//")]:
        run(stmt)
    print("constraints created")


# ---------------------------------------------------------------------------
# Node loaders (batched UNWIND ... MERGE)
# ---------------------------------------------------------------------------

NODE_LOADERS = {
    "sponsors.csv": """
        UNWIND $rows AS row MERGE (s:Sponsor {id: row.id})
        SET s.name=row.name, s.type=row.type, s.country=row.country,
            s.aum_bn=toFloat(row.aum_bn), s.ecosystem=toInteger(row.ecosystem)""",
    "funds.csv": """
        UNWIND $rows AS row MERGE (f:Fund {id: row.id})
        SET f.name=row.name, f.vintage=toInteger(row.vintage), f.strategy=row.strategy""",
    "vehicles.csv": """
        UNWIND $rows AS row MERGE (v:Vehicle {id: row.id})
        SET v.name=row.name, v.type=row.type, v.jurisdiction=row.jurisdiction""",
    "companies.csv": """
        UNWIND $rows AS row MERGE (c:Company {id: row.id})
        SET c.name=row.name, c.sector=row.sector, c.country=row.country""",
    "persons.csv": """
        UNWIND $rows AS row MERGE (p:Person {id: row.id})
        SET p.name=row.name, p.role=row.role""",
    "countries.csv": """
        UNWIND $rows AS row MERGE (c:Country {code: row.code})
        SET c.name=row.name, c.region=row.region""",
    "enterprises.csv": """
        UNWIND $rows AS row MERGE (e:Enterprise {id: row.id}) SET e.name=row.name""",
    "segments.csv": """
        UNWIND $rows AS row MERGE (s:Segment {id: row.id})
        SET s.name=row.name, s.segment_type=row.segment_type""",
    "legal_entities.csv": """
        UNWIND $rows AS row MERGE (l:LegalEntity {id: row.id})
        SET l.name=row.name, l.lei=row.lei, l.entity_type=row.entity_type""",
    "facilities.csv": """
        UNWIND $rows AS row MERGE (f:Facility {id: row.id})
        SET f.type=row.type, f.amount_m=toInteger(row.amount_m), f.currency=row.currency""",
}

REL_LOADERS = {
    "rel_manages.csv": """
        UNWIND $rows AS row MATCH (s:Sponsor {id: row.sponsor_id}),(f:Fund {id: row.fund_id})
        MERGE (s)-[:MANAGES]->(f)""",
    "rel_fund_owns.csv": """
        UNWIND $rows AS row MATCH (f:Fund {id: row.fund_id}),(c:Company {id: row.company_id})
        MERGE (f)-[r:OWNS_PCT]->(c) SET r.pct=toFloat(row.pct)""",
    "rel_vehicle_holds.csv": """
        UNWIND $rows AS row MATCH (v:Vehicle {id: row.vehicle_id}),(c:Company {id: row.company_id})
        MERGE (v)-[r:HOLDS_PCT]->(c) SET r.pct=toFloat(row.pct)""",
    "rel_participates.csv": """
        UNWIND $rows AS row MATCH (s:Sponsor {id: row.sponsor_id}),(v:Vehicle {id: row.vehicle_id})
        MERGE (s)-[:PARTICIPATES_IN]->(v)""",
    "rel_coinvests.csv": """
        UNWIND $rows AS row MATCH (a:Sponsor {id: row.sponsor_a}),(b:Sponsor {id: row.sponsor_b})
        MERGE (a)-[r:CO_INVESTS_WITH]->(b) SET r.deals=toInteger(row.deals)""",
    "rel_influences.csv": """
        UNWIND $rows AS row MATCH (s:Sponsor {id: row.sponsor_id}),(c:Company {id: row.company_id})
        MERGE (s)-[r:INFLUENCES]->(c) SET r.influence_type=row.influence_type""",
    "rel_company_owns.csv": """
        UNWIND $rows AS row MATCH (a:Company {id: row.parent_company_id}),(b:Company {id: row.child_company_id})
        MERGE (a)-[r:OWNS_PCT]->(b) SET r.pct=toFloat(row.pct)""",
    "rel_director.csv": """
        UNWIND $rows AS row MATCH (p:Person {id: row.person_id}),(c:Company {id: row.company_id})
        MERGE (p)-[:DIRECTOR_OF]->(c)""",
    "rel_company_le.csv": """
        UNWIND $rows AS row MATCH (c:Company {id: row.company_id}),(l:LegalEntity {id: row.legal_entity_id})
        MERGE (c)-[:IS_LEGAL_ENTITY]->(l)""",
    "rel_incorporated.csv": """
        UNWIND $rows AS row MATCH (l:LegalEntity {id: row.legal_entity_id}),(c:Country {code: row.country_code})
        MERGE (l)-[:INCORPORATED_IN]->(c)""",
    "rel_parent_of.csv": """
        UNWIND $rows AS row MATCH (a:LegalEntity {id: row.parent_le_id}),(b:LegalEntity {id: row.child_le_id})
        MERGE (a)-[:PARENT_OF]->(b)""",
    "rel_part_of.csv": """
        UNWIND $rows AS row MATCH (l:LegalEntity {id: row.legal_entity_id}),(e:Enterprise {id: row.enterprise_id})
        MERGE (l)-[:PART_OF]->(e)""",
    "rel_classified.csv": """
        UNWIND $rows AS row MATCH (l:LegalEntity {id: row.legal_entity_id}),(s:Segment {id: row.segment_id})
        MERGE (l)-[:CLASSIFIED_AS]->(s)""",
    "rel_has_exposure.csv": """
        UNWIND $rows AS row MATCH (l:LegalEntity {id: row.legal_entity_id}),(f:Facility {id: row.facility_id})
        MERGE (l)-[:HAS_EXPOSURE]->(f)""",
    "rel_guarantees.csv": """
        UNWIND $rows AS row MATCH (a:LegalEntity {id: row.guarantor_le_id}),(b:LegalEntity {id: row.beneficiary_le_id})
        MERGE (a)-[r:GUARANTEES]->(b) SET r.amount_m=toFloat(row.amount_m)""",
}


def load_all() -> None:
    for name, query in NODE_LOADERS.items():
        run(query, rows=rows(name))
        print(f"  loaded nodes      {name}")
    for name, query in REL_LOADERS.items():
        run(query, rows=rows(name))
        print(f"  loaded rels       {name}")


# ---------------------------------------------------------------------------
# AI lens (Graph Data Science)
# ---------------------------------------------------------------------------

def drop_graph(name: str) -> None:
    try:
        run(f"CALL gds.graph.drop('{name}')")
    except Exception:
        pass


def run_ai_lens() -> None:
    print("running AI lens (GDS)...")
    for g in ["ownership", "coinvest", "invest", "exposure", "exposure_u"]:
        drop_graph(g)

    # UC1 influence
    run("""CALL gds.graph.project('ownership',
        ['Sponsor','Fund','Vehicle','Company','Person'],
        {MANAGES:{orientation:'NATURAL'}, OWNS_PCT:{orientation:'NATURAL'},
         HOLDS_PCT:{orientation:'NATURAL'}, PARTICIPATES_IN:{orientation:'NATURAL'},
         INFLUENCES:{orientation:'NATURAL'}, DIRECTOR_OF:{orientation:'NATURAL'}})""")
    run("CALL gds.pageRank.write('ownership', {writeProperty:'influenceScore', maxIterations:30})")
    run("CALL gds.betweenness.write('ownership', {writeProperty:'betweenness'})")
    print("  UC1: influenceScore + betweenness written")

    # UC1 sponsor ecosystems
    run("""CALL gds.graph.project('coinvest','Sponsor',
        {CO_INVESTS_WITH:{orientation:'UNDIRECTED', properties:'deals'}})""")
    run("CALL gds.louvain.write('coinvest', {writeProperty:'communityId', relationshipWeightProperty:'deals'})")
    print("  UC1: sponsor communityId written")

    # UC1 inferred relationships (node similarity)
    run("""CALL gds.graph.project.cypher('invest',
        'MATCH (n) WHERE n:Sponsor OR n:Company RETURN id(n) AS id, labels(n) AS labels',
        'MATCH (s:Sponsor)-[:MANAGES]->(:Fund)-[:OWNS_PCT]->(c:Company) RETURN id(s) AS source, id(c) AS target
         UNION
         MATCH (s:Sponsor)-[:PARTICIPATES_IN]->(:Vehicle)-[:HOLDS_PCT]->(c:Company) RETURN id(s) AS source, id(c) AS target')""")
    run("""CALL gds.nodeSimilarity.write('invest',
        {writeRelationshipType:'SIMILAR_TO', writeProperty:'score', topK:3})""")
    print("  UC1: SIMILAR_TO inferred relationships written")

    # UC2 risk score
    run("""CALL gds.graph.project('exposure','LegalEntity',
        {GUARANTEES:{orientation:'NATURAL', properties:{amount_m:{defaultValue:1.0}}},
         PARENT_OF:{orientation:'NATURAL', properties:{amount_m:{defaultValue:1.0}}}})""")
    run("""CALL gds.pageRank.write('exposure',
        {writeProperty:'riskScore', relationshipWeightProperty:'amount_m', maxIterations:30})""")
    print("  UC2: riskScore written")

    # UC2 emergent groupings
    run("""CALL gds.graph.project('exposure_u','LegalEntity',
        {GUARANTEES:{orientation:'UNDIRECTED'}, PARENT_OF:{orientation:'UNDIRECTED'}})""")
    run("CALL gds.louvain.write('exposure_u', {writeProperty:'exposureCommunity'})")
    print("  UC2: exposureCommunity written")

    for g in ["ownership", "coinvest", "invest", "exposure", "exposure_u"]:
        drop_graph(g)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------

def verify() -> None:
    print("\nNode counts by label:")
    recs, _, _ = run(
        "MATCH (n) UNWIND labels(n) AS l RETURN l AS label, count(*) AS n ORDER BY n DESC")
    for r in recs:
        print(f"  {r['label']:14s} {r['n']:5d}")

    print("Relationship counts by type:")
    recs, _, _ = run(
        "MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY n DESC")
    for r in recs:
        print(f"  {r['t']:18s} {r['n']:5d}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-gds", action="store_true", help="skip the GDS AI lens")
    args = parser.parse_args()

    print(f"Connecting to {URI} (db={DATABASE})")
    driver.verify_connectivity()
    create_constraints()
    print("Loading data...")
    load_all()
    if not args.no_gds:
        run_ai_lens()
    verify()
    driver.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
