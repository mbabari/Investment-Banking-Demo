// =============================================================================
// UC2 - Cross-Border Enterprise, Segment & Exposure View
// Run these interactively in Neo4j Browser / Bloom to tell the story.
// =============================================================================

// ---- 1. Unified enterprise graph: one client group across jurisdictions ----
MATCH p = (e:Enterprise {id: 'EN001'})<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(:Country)
RETURN p;

// ---- 2. Cross-border legal-entity hierarchy for an enterprise --------------
MATCH (e:Enterprise {id: 'EN001'})<-[:PART_OF]-(l:LegalEntity)
OPTIONAL MATCH chain = (l)-[:PARENT_OF*]->(:LegalEntity)
RETURN l, chain;

// ---- 3. Same structure, multiple views (no restructuring of the data) ------
// View A: by jurisdiction
MATCH (e:Enterprise {id: 'EN001'})<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(c:Country)
RETURN c.name AS view_jurisdiction, count(l) AS entities, collect(l.id)[0..8] AS sample
ORDER BY entities DESC;

// View B: by segment (region / business unit / client grouping)
MATCH (e:Enterprise {id: 'EN001'})<-[:PART_OF]-(l:LegalEntity)-[:CLASSIFIED_AS]->(s:Segment)
RETURN s.segment_type AS view_type, s.name AS segment, count(l) AS entities
ORDER BY view_type, entities DESC;

// ---- 4. Total exposure for an enterprise, by jurisdiction & currency -------
MATCH (e:Enterprise {id: 'EN001'})<-[:PART_OF]-(l:LegalEntity)-[:HAS_EXPOSURE]->(f:Facility)
MATCH (l)-[:INCORPORATED_IN]->(c:Country)
RETURN c.name AS jurisdiction, f.currency AS ccy,
       round(sum(f.amount_m)) AS exposure_m, count(f) AS facilities
ORDER BY exposure_m DESC;

// ---- 5. Hidden exposure pathways: how a guarantee chain connects entities --
// Shortest guarantee path between two legal entities (systemic linkage).
MATCH (a:LegalEntity {id: 'LE0001'}), (b:LegalEntity {id: 'LE0050'})
MATCH p = shortestPath((a)-[:GUARANTEES*..6]->(b))
RETURN p;

// ---- 6. Guarantee exposure cascade from a single entity --------------------
MATCH p = (l:LegalEntity {id: 'LE0001'})-[:GUARANTEES*1..3]->(downstream:LegalEntity)
RETURN p LIMIT 100;

// ---- 7. Cross-border footprint: enterprises spanning the most countries ----
MATCH (e:Enterprise)<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(c:Country)
RETURN e.name AS enterprise, count(DISTINCT c) AS countries,
       collect(DISTINCT c.name) AS jurisdictions
ORDER BY countries DESC;

// ---- 8. Exposure concentration by segment (e.g. Leveraged Finance) ---------
MATCH (s:Segment {segment_type: 'BusinessUnit'})<-[:CLASSIFIED_AS]-(l:LegalEntity)-[:HAS_EXPOSURE]->(f:Facility)
RETURN s.name AS business_unit, round(sum(f.amount_m)) AS exposure_m,
       count(DISTINCT l) AS entities
ORDER BY exposure_m DESC;

// ---- AI lens read-backs (populate scores first with 05_gds_ai_lens.cypher) -

// 9. Dynamic risk / importance score (exposure-weighted PageRank) on entities.
MATCH (l:LegalEntity) WHERE l.riskScore IS NOT NULL
RETURN l.id AS legal_entity, l.name AS name, round(l.riskScore, 4) AS riskScore
ORDER BY riskScore DESC LIMIT 20;

// 10. Emergent enterprise groupings (communities) that may cross formal ones.
MATCH (l:LegalEntity) WHERE l.exposureCommunity IS NOT NULL
RETURN l.exposureCommunity AS community, count(*) AS entities,
       collect(DISTINCT l.id)[0..10] AS sample
ORDER BY entities DESC LIMIT 15;
