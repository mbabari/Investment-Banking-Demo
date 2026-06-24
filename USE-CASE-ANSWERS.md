# Use-case answers — how the graph addresses each requirement

This maps every point in the customer's two use cases to a concrete answer on the
graph: **how Neo4j models/solves it**, a **Cypher example**, and an **LLM
natural-language question** you can ask through the read-only `neo4j` MCP server.

- Data is fully synthetic, loaded on a Neo4j Aura DS instance.
- Worked answers with live results are in [`mcp/qa-cookbook.md`](mcp/qa-cookbook.md).
- Interactive query packs: [`cypher/03_uc1_ownership.cypher`](cypher/03_uc1_ownership.cypher), [`cypher/04_uc2_exposure.cypher`](cypher/04_uc2_exposure.cypher), [`cypher/05_gds_ai_lens.cypher`](cypher/05_gds_ai_lens.cypher).

## Graph model at a glance

**UC1 nodes:** `Sponsor`, `Fund`, `Vehicle`, `Company`, `Person`
**UC1 relationships:** `MANAGES`, `OWNS_PCT {pct}`, `HOLDS_PCT {pct}`, `PARTICIPATES_IN`, `CO_INVESTS_WITH {deals}`, `INFLUENCES {influence_type}`, `DIRECTOR_OF`

**UC2 nodes:** `LegalEntity`, `Country`, `Enterprise`, `Segment {segment_type}`, `Facility {amount_m, currency}`
**UC2 relationships:** `IS_LEGAL_ENTITY`, `INCORPORATED_IN`, `PARENT_OF`, `PART_OF`, `CLASSIFIED_AS`, `HAS_EXPOSURE`, `GUARANTEES {amount_m}`

**AI-lens properties (written by Graph Data Science):** `influenceScore`, `betweenness`, `communityId` (Sponsor); `riskScore`, `exposureCommunity` (LegalEntity); `SIMILAR_TO {score}` (inferred edges).

---

# Use Case 1 — Ownership, Influence & Relationship Intelligence

## Problem focus → how the graph solves it

| What traditional models struggle with | How the graph handles it |
|---|---|
| Overlapping ownership (multiple sponsors, shared investments) | Many `OWNS_PCT` / `HOLDS_PCT` edges can point at the same `Company`; no rigid single-parent table |
| Non-ownership relationships (influence, alignment, co-investment) | First-class edges: `INFLUENCES`, `CO_INVESTS_WITH`, `PARTICIPATES_IN`, `DIRECTOR_OF` |
| Indirect connections (shared sponsors/vehicles, parallel investments) | Variable-length traversal (`*1..n`) finds paths no join can express cheaply |

## Demo capability 1 — Model complex, many-to-many ownership and affiliation

Multiple owners (funds, vehicles, other companies) converge on one company.

```cypher
MATCH (owner)-[r:OWNS_PCT|HOLDS_PCT]->(c:Company {id:'CO001'})
RETURN owner, r, c;
```

*Ask the LLM:* **"Who owns company CO001, and through which funds or vehicles, with what percentages?"**

## Demo capability 2 — Represent different relationship types

Ownership, influence, participation and affiliation, side by side for one sponsor.

```cypher
MATCH (s:Sponsor {id:'SP001'})-[r:MANAGES|PARTICIPATES_IN|CO_INVESTS_WITH|INFLUENCES]->(x)
RETURN s, r, x;
```

*Ask the LLM:* **"Show all the different relationship types sponsor SP001 has — what it manages, co-invests in, participates in, and influences."**

## Demo capability 3 — Traverse direct AND indirect relationships

Two sponsors linked only through a shared portfolio company (indirect connection).

```cypher
MATCH (s1:Sponsor)-[:MANAGES|PARTICIPATES_IN]->()-[:OWNS_PCT|HOLDS_PCT]->(c:Company)
            <-[:OWNS_PCT|HOLDS_PCT]-()<-[:MANAGES|PARTICIPATES_IN]-(s2:Sponsor)
WHERE s1.id < s2.id
RETURN s1.name AS sponsorA, s2.name AS sponsorB,
       count(DISTINCT c) AS sharedCompanies, collect(DISTINCT c.name)[0..5] AS examples
ORDER BY sharedCompanies DESC LIMIT 10;
```

*Ask the LLM:* **"Find pairs of sponsors that invest in the same companies but have no direct link between them."**

## Demo capability 4 — Same entity in multiple roles

A `Company` that is both owned by a fund and itself owns other companies.

```cypher
MATCH (f:Fund)-[:OWNS_PCT]->(c:Company)-[:OWNS_PCT]->(sub:Company)
RETURN c.name AS company, count(DISTINCT sub) AS subsidiaries,
       collect(DISTINCT sub.name)[0..5] AS ownsStakesIn
ORDER BY subsidiaries DESC LIMIT 15;
```

*Ask the LLM:* **"Which companies are both owned by a fund and also own stakes in other companies?"**

## AI lens 1 — Identify / suggest missing or inferred relationships

Node Similarity wrote `SIMILAR_TO`; surface high-overlap sponsors with no formal link.

```cypher
MATCH (a:Sponsor)-[s:SIMILAR_TO]->(b:Sponsor)
WHERE a.id < b.id AND NOT (a)-[:CO_INVESTS_WITH]-(b)
RETURN DISTINCT a.name AS sponsorA, b.name AS sponsorB, round(s.score,3) AS similarity
ORDER BY similarity DESC LIMIT 10;
```

*Ask the LLM:* **"Find sponsors with very similar portfolios that aren't directly connected — relationships we should probably know about."**

## AI lens 2 — Detect clusters (sponsor ecosystems, co-investment networks)

Louvain community detection wrote `communityId`.

```cypher
MATCH (s:Sponsor)
RETURN s.communityId AS ecosystem, count(*) AS sponsors,
       collect(s.name)[0..6] AS members, round(avg(s.aum_bn),1) AS avgAumBn
ORDER BY sponsors DESC;
```

*Ask the LLM:* **"What sponsor ecosystems or co-investment communities exist in the data, and who is in each?"**

## AI lens 3 — Highlight non-obvious connections (influence / alignment)

PageRank (`influenceScore`) ranks influence; `betweenness` flags structural bridges.

```cypher
MATCH (n) WHERE n.influenceScore IS NOT NULL
RETURN labels(n)[0] AS type, n.name AS name,
       round(n.influenceScore,4) AS influenceScore,
       round(coalesce(n.betweenness,0),2) AS betweenness
ORDER BY n.influenceScore DESC LIMIT 12;
```

*Ask the LLM:* **"Which entities are most influential in the network, and which ones act as bridges between otherwise separate groups?"**

## Value delivered
- **Influence across networks:** `influenceScore` + indirect traversal.
- **Deal origination / targeting:** `SIMILAR_TO` inferred leads + ecosystem clusters.
- **Visibility beyond formal hierarchies:** non-ownership edges + multi-hop paths.

---

# Use Case 2 — Cross-Border Enterprise, Segment & Exposure View

## Problem focus → how the graph solves it

| What traditional models struggle with | How the graph handles it |
|---|---|
| Enterprise views fragmented across geographies/systems | All legal entities connect to one `Enterprise` via `PART_OF`; `INCORPORATED_IN` ties to `Country` |
| Segmentation doesn't align to legal structure | `CLASSIFIED_AS` to `Segment` nodes (region / business unit / grouping) overlay the legal tree without changing it |
| Exposure/risk spread across loosely connected entities | `HAS_EXPOSURE` to `Facility`, plus `GUARANTEES` edges that chain risk between entities |

## Demo capability 1 — Connect legal entities across countries into one graph

```cypher
MATCH p = (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(:Country)
RETURN p;
```

*Ask the LLM:* **"Show enterprise EN006 as one connected group — its legal entities and the countries they're incorporated in."**

## Demo capability 2 — Multiple views of the same structure, no restructuring

Same entities, sliced by jurisdiction OR by segment type — without changing the data.

```cypher
// View A — by jurisdiction
MATCH (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(c:Country)
RETURN 'jurisdiction' AS view, c.name AS bucket, count(l) AS entities
ORDER BY entities DESC;

// View B — by segment (region / business unit / client grouping)
MATCH (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:CLASSIFIED_AS]->(s:Segment)
RETURN s.segment_type AS view, s.name AS bucket, count(l) AS entities
ORDER BY view, entities DESC;
```

*Ask the LLM:* **"Show enterprise EN006's entities grouped by jurisdiction, and separately by business unit and client grouping."**

## Demo capability 3 — Traverse across regions, entities and relationship types

Cross-border nested ownership (the "Russian-doll" structure) for one entity.

```cypher
MATCH p = (root:LegalEntity {id:'LE0161'})-[:PARENT_OF*]->(child:LegalEntity)
OPTIONAL MATCH (child)-[:INCORPORATED_IN]->(c:Country)
RETURN p, c.name AS country;
```

*Ask the LLM:* **"Starting from legal entity LE0161, peel back every layer it controls and tell me which jurisdictions appear as you go deeper."**

## Demo capability 4 — Consistent legal-entity anchor + flexible aggregation

`LegalEntity` is always the anchor; aggregate exposure up to any dimension on the fly.

```cypher
MATCH (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:HAS_EXPOSURE]->(f:Facility)
MATCH (l)-[:INCORPORATED_IN]->(c:Country)
RETURN c.name AS jurisdiction, f.currency AS ccy,
       round(sum(f.amount_m)) AS exposure_m, count(f) AS facilities
ORDER BY exposure_m DESC;
```

*Ask the LLM:* **"What is enterprise EN006's total exposure, broken down by jurisdiction and currency?"**

## AI lens 1 — Identify hidden exposure pathways

Guarantee chains link entities that look unrelated on the org chart.

```cypher
// Guarantee cascade from one entity
MATCH p = (l:LegalEntity {id:'LE0032'})-[:GUARANTEES*1..4]->(:LegalEntity)
RETURN p LIMIT 100;

// Shortest guarantee pathway between two specific entities
MATCH p = shortestPath((:LegalEntity {id:'LE0032'})-[:GUARANTEES*..10]-(:LegalEntity {id:'LE0066'}))
RETURN [n IN nodes(p) | n.id] AS path, length(p) AS hops;
```

*Ask the LLM:* **"Is there a guarantee pathway connecting LE0032 and LE0066, and what entities sit in between?"**

## AI lens 2 — Surface meaningful groupings not explicitly defined

`exposureCommunity` (Louvain) finds clusters that cross formal enterprise boundaries.

```cypher
MATCH (le:LegalEntity)-[:PART_OF]->(en:Enterprise)
WITH le.exposureCommunity AS community, count(DISTINCT en) AS enterprises,
     collect(DISTINCT en.name) AS spanned, count(DISTINCT le) AS entities
WHERE enterprises > 1
RETURN community, enterprises, entities, spanned
ORDER BY enterprises DESC, entities DESC LIMIT 10;
```

*Ask the LLM:* **"Are there clusters of legal entities that are economically connected across different enterprises, even though the org chart treats them separately?"**

## AI lens 3 — Dynamic risk / importance scoring by connectivity

Exposure-weighted PageRank wrote `riskScore` (importance by connectivity + size).

```cypher
MATCH (le:LegalEntity)
RETURN le.id AS id, le.name AS name, round(le.riskScore,3) AS riskScore,
       le.exposureCommunity AS exposureCommunity
ORDER BY le.riskScore DESC LIMIT 10;
```

*Ask the LLM:* **"Which legal entities carry the highest systemic-risk score, where are they, and why are they risky?"**

## Value delivered
- **Holistic enterprise view:** one connected graph across jurisdictions and segments.
- **Cross-border coverage:** legal-entity anchor + flexible aggregation by any dimension.
- **Interconnected exposure:** guarantee pathways + connectivity-based risk scoring.

---

# Flagship "one client" story (ties UC2 together)

Enterprise **EN006** (**Farmer Group**), anchored at **LE0161**, spans **37 legal entities
across 12 jurisdictions** — and the two single highest-risk entities in the whole book,
**LE0209** (Mauritius) and **LE0104** (UAE), are buried deep inside it.

1. *"Tell me about LE0161 and the enterprise it belongs to."*
2. *"Peel back everything LE0161 controls, layer by layer, with jurisdictions."*
3. *"Within enterprise EN006, which entities have the highest risk score?"* → LE0209, LE0104
4. *"How do LE0209 and LE0104 connect back up to LE0161, and where are they incorporated?"*
5. *"Show me the Cypher you used."* (traceability / audit)

**Punchline:** the riskiest entities were hidden several layers down, offshore, inside what
looked like a single client — the graph surfaces them in one question.

---

# How to run

- **Natural language:** ask the questions above in Cursor / Claude Desktop with the `neo4j`
  MCP server connected (see [`mcp/README.md`](mcp/README.md)). The model writes and runs the
  Cypher and can show its working.
- **Direct Cypher:** paste any block into Neo4j Browser on the Aura instance, or open the
  `cypher/*.cypher` packs.
- **Visual:** the web app (`web/`, http://localhost:3000) renders UC1/UC2 with the AI-lens toggle.
