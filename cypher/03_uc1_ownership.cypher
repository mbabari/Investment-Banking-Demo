// =============================================================================
// UC1 - Ownership, Influence & Relationship Intelligence
// Run these interactively in Neo4j Browser / Bloom to tell the story.
// =============================================================================

// ---- 1. Direct ownership of a company (who owns what, and how much) --------
// Many-to-many: a single company is reached by multiple funds/vehicles/companies.
MATCH path = (owner)-[r:OWNS_PCT|HOLDS_PCT]->(c:Company {id: 'CO001'})
RETURN path;

// ---- 2. Full sponsor -> fund -> company ownership chain --------------------
MATCH p = (s:Sponsor)-[:MANAGES]->(:Fund)-[:OWNS_PCT]->(c:Company)
RETURN p LIMIT 100;

// ---- 3. The same entity in multiple roles ----------------------------------
// Companies that are BOTH owned by a fund AND own another company.
MATCH (f:Fund)-[:OWNS_PCT]->(c:Company)-[:OWNS_PCT]->(sub:Company)
RETURN c.name AS company, collect(DISTINCT sub.name)[0..5] AS owns_stakes_in,
       count(DISTINCT sub) AS num_subsidiaries
ORDER BY num_subsidiaries DESC LIMIT 15;

// ---- 4. Indirect / non-obvious connections: two sponsors linked via a -------
//        shared company (co-investment overlap) within N hops.
MATCH (s1:Sponsor)-[:MANAGES]->(:Fund)-[:OWNS_PCT]->(c:Company)<-[:OWNS_PCT]-(:Fund)<-[:MANAGES]-(s2:Sponsor)
WHERE s1.id < s2.id
RETURN s1.name AS sponsor_a, s2.name AS sponsor_b,
       collect(DISTINCT c.name)[0..5] AS shared_companies,
       count(DISTINCT c) AS overlap
ORDER BY overlap DESC LIMIT 20;

// ---- 5. Non-ownership influence vs ownership side by side ------------------
MATCH (s:Sponsor)-[i:INFLUENCES]->(c:Company)
RETURN s.name AS sponsor, i.influence_type AS influence, c.name AS company
LIMIT 25;

// ---- 6. Shared directors (a soft signal of alignment / inferred links) -----
MATCH (p:Person)-[:DIRECTOR_OF]->(c1:Company),
      (p)-[:DIRECTOR_OF]->(c2:Company)
WHERE c1.id < c2.id
RETURN p.name AS director, c1.name AS company_a, c2.name AS company_b;

// ---- 7. Co-investment vehicles: which sponsors share which SPVs -------------
MATCH (s:Sponsor)-[:PARTICIPATES_IN]->(v:Vehicle)-[:HOLDS_PCT]->(c:Company)
RETURN v.name AS vehicle, v.jurisdiction AS jurisdiction,
       collect(DISTINCT s.name) AS participating_sponsors,
       collect(DISTINCT c.name) AS holdings;

// ---- 8. Whole neighbourhood around one sponsor (great for Bloom) -----------
MATCH p = (s:Sponsor {id: 'SP001'})-[:MANAGES|PARTICIPATES_IN|CO_INVESTS_WITH|INFLUENCES*1..2]-(x)
RETURN p LIMIT 200;

// ---- AI lens read-backs (populate scores first with 05_gds_ai_lens.cypher) -

// 9. Most influential sponsors/companies by PageRank.
MATCH (n) WHERE n.influenceScore IS NOT NULL
RETURN labels(n)[0] AS type, coalesce(n.name, n.id) AS name,
       round(n.influenceScore, 4) AS influenceScore
ORDER BY influenceScore DESC LIMIT 20;

// 10. Sponsor ecosystems discovered by community detection.
MATCH (s:Sponsor) WHERE s.communityId IS NOT NULL
RETURN s.communityId AS ecosystem, collect(s.name) AS sponsors,
       count(*) AS size
ORDER BY size DESC;

// 11. Top inferred ("missing") relationships from node similarity.
MATCH (a)-[r:SIMILAR_TO]->(b)
WHERE r.score IS NOT NULL
RETURN coalesce(a.name, a.id) AS entity_a, coalesce(b.name, b.id) AS entity_b,
       round(r.score, 3) AS similarity
ORDER BY similarity DESC LIMIT 25;
