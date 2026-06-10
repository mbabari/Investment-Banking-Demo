// Load the synthetic data with LOAD CSV.
//
// Aura cannot read local files, so LOAD CSV reads the committed CSVs from the
// public GitHub repo over HTTPS. Replace the base URL below if you fork/rename
// the repo. The Python loader (scripts/load_to_aura.py) is an alternative that
// reads the local files directly via the driver.
//
// Run cypher/01_constraints.cypher first.

// :param base => 'https://raw.githubusercontent.com/mbabari/Investment-Banking-Demo/main/data/'

// ---------------------------------------------------------------------------
// Nodes
// ---------------------------------------------------------------------------
LOAD CSV WITH HEADERS FROM $base + 'sponsors.csv' AS row
MERGE (s:Sponsor {id: row.id})
SET s.name = row.name, s.type = row.type, s.country = row.country,
    s.aum_bn = toFloat(row.aum_bn), s.ecosystem = toInteger(row.ecosystem);

LOAD CSV WITH HEADERS FROM $base + 'funds.csv' AS row
MERGE (f:Fund {id: row.id})
SET f.name = row.name, f.vintage = toInteger(row.vintage), f.strategy = row.strategy;

LOAD CSV WITH HEADERS FROM $base + 'vehicles.csv' AS row
MERGE (v:Vehicle {id: row.id})
SET v.name = row.name, v.type = row.type, v.jurisdiction = row.jurisdiction;

LOAD CSV WITH HEADERS FROM $base + 'companies.csv' AS row
MERGE (c:Company {id: row.id})
SET c.name = row.name, c.sector = row.sector, c.country = row.country;

LOAD CSV WITH HEADERS FROM $base + 'persons.csv' AS row
MERGE (p:Person {id: row.id})
SET p.name = row.name, p.role = row.role;

LOAD CSV WITH HEADERS FROM $base + 'countries.csv' AS row
MERGE (c:Country {code: row.code})
SET c.name = row.name, c.region = row.region;

LOAD CSV WITH HEADERS FROM $base + 'enterprises.csv' AS row
MERGE (e:Enterprise {id: row.id})
SET e.name = row.name;

LOAD CSV WITH HEADERS FROM $base + 'segments.csv' AS row
MERGE (s:Segment {id: row.id})
SET s.name = row.name, s.segment_type = row.segment_type;

LOAD CSV WITH HEADERS FROM $base + 'legal_entities.csv' AS row
MERGE (l:LegalEntity {id: row.id})
SET l.name = row.name, l.lei = row.lei, l.entity_type = row.entity_type;

LOAD CSV WITH HEADERS FROM $base + 'facilities.csv' AS row
MERGE (f:Facility {id: row.id})
SET f.type = row.type, f.amount_m = toInteger(row.amount_m), f.currency = row.currency;

// ---------------------------------------------------------------------------
// Relationships
// ---------------------------------------------------------------------------
LOAD CSV WITH HEADERS FROM $base + 'rel_manages.csv' AS row
MATCH (s:Sponsor {id: row.sponsor_id}), (f:Fund {id: row.fund_id})
MERGE (s)-[:MANAGES]->(f);

LOAD CSV WITH HEADERS FROM $base + 'rel_fund_owns.csv' AS row
MATCH (f:Fund {id: row.fund_id}), (c:Company {id: row.company_id})
MERGE (f)-[r:OWNS_PCT]->(c) SET r.pct = toFloat(row.pct);

LOAD CSV WITH HEADERS FROM $base + 'rel_vehicle_holds.csv' AS row
MATCH (v:Vehicle {id: row.vehicle_id}), (c:Company {id: row.company_id})
MERGE (v)-[r:HOLDS_PCT]->(c) SET r.pct = toFloat(row.pct);

LOAD CSV WITH HEADERS FROM $base + 'rel_participates.csv' AS row
MATCH (s:Sponsor {id: row.sponsor_id}), (v:Vehicle {id: row.vehicle_id})
MERGE (s)-[:PARTICIPATES_IN]->(v);

LOAD CSV WITH HEADERS FROM $base + 'rel_coinvests.csv' AS row
MATCH (a:Sponsor {id: row.sponsor_a}), (b:Sponsor {id: row.sponsor_b})
MERGE (a)-[r:CO_INVESTS_WITH]->(b) SET r.deals = toInteger(row.deals);

LOAD CSV WITH HEADERS FROM $base + 'rel_influences.csv' AS row
MATCH (s:Sponsor {id: row.sponsor_id}), (c:Company {id: row.company_id})
MERGE (s)-[r:INFLUENCES]->(c) SET r.influence_type = row.influence_type;

LOAD CSV WITH HEADERS FROM $base + 'rel_company_owns.csv' AS row
MATCH (a:Company {id: row.parent_company_id}), (b:Company {id: row.child_company_id})
MERGE (a)-[r:OWNS_PCT]->(b) SET r.pct = toFloat(row.pct);

LOAD CSV WITH HEADERS FROM $base + 'rel_director.csv' AS row
MATCH (p:Person {id: row.person_id}), (c:Company {id: row.company_id})
MERGE (p)-[:DIRECTOR_OF]->(c);

LOAD CSV WITH HEADERS FROM $base + 'rel_company_le.csv' AS row
MATCH (c:Company {id: row.company_id}), (l:LegalEntity {id: row.legal_entity_id})
MERGE (c)-[:IS_LEGAL_ENTITY]->(l);

LOAD CSV WITH HEADERS FROM $base + 'rel_incorporated.csv' AS row
MATCH (l:LegalEntity {id: row.legal_entity_id}), (c:Country {code: row.country_code})
MERGE (l)-[:INCORPORATED_IN]->(c);

LOAD CSV WITH HEADERS FROM $base + 'rel_parent_of.csv' AS row
MATCH (a:LegalEntity {id: row.parent_le_id}), (b:LegalEntity {id: row.child_le_id})
MERGE (a)-[:PARENT_OF]->(b);

LOAD CSV WITH HEADERS FROM $base + 'rel_part_of.csv' AS row
MATCH (l:LegalEntity {id: row.legal_entity_id}), (e:Enterprise {id: row.enterprise_id})
MERGE (l)-[:PART_OF]->(e);

LOAD CSV WITH HEADERS FROM $base + 'rel_classified.csv' AS row
MATCH (l:LegalEntity {id: row.legal_entity_id}), (s:Segment {id: row.segment_id})
MERGE (l)-[:CLASSIFIED_AS]->(s);

LOAD CSV WITH HEADERS FROM $base + 'rel_has_exposure.csv' AS row
MATCH (l:LegalEntity {id: row.legal_entity_id}), (f:Facility {id: row.facility_id})
MERGE (l)-[:HAS_EXPOSURE]->(f);

LOAD CSV WITH HEADERS FROM $base + 'rel_guarantees.csv' AS row
MATCH (a:LegalEntity {id: row.guarantor_le_id}), (b:LegalEntity {id: row.beneficiary_le_id})
MERGE (a)-[r:GUARANTEES]->(b) SET r.amount_m = toFloat(row.amount_m);
