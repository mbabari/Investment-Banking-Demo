# MCP Q&A Cookbook — Cypher + live answers

Each question from [`README.md`](./README.md) with the Cypher to run and the answer
returned from the graph (via the read-only `neo4j` MCP
server) on **2026-06-23**. Copy any block into Neo4j Browser to reproduce.

> Data is synthetic. Numbers below are a snapshot — re-run to refresh.

---

## UC1 — Ownership, Influence & Relationship Intelligence

### 1. Which sponsors co-invest with each other the most, and in which companies?

"Co-invest" = both sponsors hold a stake in the same company through their funds or
co-investment vehicles. (There is also an explicit `CO_INVESTS_WITH` edge carrying a
`deals` count; this query measures *actual* shared ownership, which is the stronger signal.)

```cypher
MATCH (a:Sponsor)-[:MANAGES|PARTICIPATES_IN]->()-[:OWNS_PCT|HOLDS_PCT]->(c:Company)
MATCH (b:Sponsor)-[:MANAGES|PARTICIPATES_IN]->()-[:OWNS_PCT|HOLDS_PCT]->(c)
WHERE a.id < b.id
RETURN a.name AS sponsorA, b.name AS sponsorB, count(DISTINCT c) AS sharedCompanies,
       collect(DISTINCT c.name)[0..5] AS examples
ORDER BY sharedCompanies DESC LIMIT 10;
```

**Answer:** Two co-investment clusters dominate.

| Sponsor A | Sponsor B | Shared | Example companies |
|---|---|--:|---|
| Henderson, Ramirez & Lewis Capital | Abbott-Munoz Capital | 10 | Baxter Inc, Diaz Inc, Garcia/Humphrey/Baker, Nolan-Flynn |
| Garcia-James Capital | Abbott-Munoz Capital | 10 | Brown/Valdez/Lucas, Jones Inc, West/Henderson/Ramirez, Diaz Inc |
| Blair PLC Capital | Dudley Group Capital | 9 | Ross LLC, Holmes/Williams/Wright, White-Estes, Robinson-Brock |
| Blair PLC Capital | Mcclure, Ward & Lee Capital | 9 | Ross LLC, Anderson Group, Jones-Young, Robinson-Brock |
| Gardner, Robinson & Lawrence Capital | Abbott-Munoz Capital | 8 | Garcia/Humphrey/Baker, Rasmussen LLC, Hill Inc |
| Blair PLC Capital | Arnold Ltd Capital | 8 | Ross LLC, Anderson Group, Mitchell/Nelson/Flores |
| Dudley Group Capital | Mcclure, Ward & Lee Capital | 8 | Johnson-Doyle, May-Ross, Bentley/Byrd/Orr |

- **Cluster A** ("Abbott-Munoz"): Abbott-Munoz, Henderson/Ramirez/Lewis, Garcia-James, Gardner/Robinson/Lawrence — recurring on Diaz Inc, Garcia/Humphrey/Baker, West/Henderson/Ramirez.
- **Cluster B** ("Blair PLC / Ross LLC"): Blair PLC, Dudley Group, Mcclure-Ward-Lee, Arnold Ltd — anchored on Ross LLC, Holmes/Williams/Wright, May-Ross.

---

### 2. Show me the companies owned both directly and through a co-investment vehicle.

```cypher
MATCH (c:Company)<-[:HOLDS_PCT]-(v:Vehicle)
MATCH (c)<-[:OWNS_PCT]-(direct)
RETURN c.name AS company,
       collect(DISTINCT v.name) AS viaVehicle,
       collect(DISTINCT direct.name) AS directOwners
ORDER BY company;
```

**Answer:** Companies held simultaneously by a fund/holding (direct `OWNS_PCT`) **and** a
co-investment SPV (`HOLDS_PCT`). Examples:

| Company | Direct owners | Via vehicle (SPV) |
|---|---|---|
| Anderson Group | Valencia Holdings I, Le Partners I | Marsh Co-Invest SPV 15 |
| Diaz Inc | Burton Partners I, Ferrell Fund IV, Martin/Rose/Obrien | Smith Co-Invest SPV 4 |
| Holmes, Williams and Wright | Rice Fund II, Maddox Fund III, Le Partners I, Walsh LLC | Shah Co-Invest SPV 3, Evans Co-Invest SPV 9 |
| Johnson-Doyle | Smith Holdings I, Herrera Holdings IV | Gilmore SPV 5, Marsh SPV 15 |
| Lewis, Kennedy and Santana | Foster Fund II, Baker Holdings II, Ross Fund I (+3) | Snow Co-Invest SPV 11 |
| Gray Group | Ellis/Baker/Hoffman/Richards holdings (5) | Carrillo Co-Invest SPV 2 |

These are the names where direct and syndicated ownership overlap — the layered structures
worth unpacking for beneficial-ownership / control analysis.

---

### 3. Which entities have the highest influence score, and why?

```cypher
MATCH (n)
WHERE n.influenceScore IS NOT NULL
RETURN labels(n)[0] AS type, n.name AS name,
       round(n.influenceScore,4) AS influenceScore,
       round(coalesce(n.betweenness,0),2) AS betweenness
ORDER BY n.influenceScore DESC LIMIT 12;
```

**Answer:** The AI lens wrote `influenceScore` (a PageRank-style centrality) onto the
ownership graph. Top-ranked are all **Companies** sitting at the convergence of many
ownership paths:

| Type | Name | influenceScore | betweenness |
|---|---|--:|--:|
| Company | Joyce, Wilson and Lam | 1.383 | 0 |
| Company | Allen-Allen | 1.255 | 0 |
| Company | Ross LLC | 0.970 | 0 |
| Company | Smith-Frost | 0.883 | 0 |
| Company | Wagner-King | 0.856 | 17 |
| Company | Donovan-Harris | 0.842 | 0 |
| Company | Sandoval-Cunningham | 0.834 | 0 |
| Company | Holmes, Williams and Wright | 0.825 | 0 |

**Why:** high influence = many incoming ownership edges from funds/vehicles/other companies
(they are the *most-owned* targets — e.g. Ross LLC and Holmes/Williams/Wright reappear from
Q1 as the heavily syndicated names). `Wagner-King` also has non-zero **betweenness**,
meaning it sits on ownership paths *between* clusters — a structural bridge.

---

### 4. Find sponsors with very similar portfolios that aren't directly connected.

The AI lens wrote `SIMILAR_TO` (Jaccard-style portfolio overlap). This finds high-similarity
pairs with **no** declared `CO_INVESTS_WITH` link — candidate hidden relationships.

```cypher
MATCH (a:Sponsor)-[s:SIMILAR_TO]->(b:Sponsor)
WHERE a.id < b.id AND NOT (a)-[:CO_INVESTS_WITH]-(b)
RETURN DISTINCT a.name AS sponsorA, b.name AS sponsorB, round(s.score,3) AS similarity
ORDER BY similarity DESC LIMIT 10;
```

**Answer:**

| Sponsor A | Sponsor B | Similarity |
|---|---|--:|
| Blair PLC Capital | Dudley Group Capital | 0.692 |
| Blair PLC Capital | Arnold Ltd Capital | 0.667 |
| Blair PLC Capital | Mcclure, Ward and Lee Capital | 0.643 |
| Garcia-James Capital | Abbott-Munoz Capital | 0.556 |
| Rodriguez, Figueroa and Sanchez Capital | Doyle Ltd Capital | 0.545 |

Blair PLC looks structurally near-identical to three peers (Dudley, Arnold, Mcclure-Ward-Lee)
without a formal co-investment edge — exactly the "same strategy, not yet linked" pattern.

---

### 5. What sponsor ecosystems (communities) exist in the data?

```cypher
MATCH (s:Sponsor)
RETURN s.communityId AS community, count(*) AS sponsors,
       collect(s.name)[0..6] AS members, round(avg(s.aum_bn),1) AS avgAumBn
ORDER BY sponsors DESC;
```

**Answer:** Louvain found **5 sponsor communities of 5 each** (25 sponsors total):

| Community | Sponsors | Avg AUM ($bn) | Members |
|--:|--:|--:|---|
| 2 | 5 | 37.2 | Rodriguez/Figueroa/Sanchez, Doyle Ltd, Mcclain/Miller/Henderson, Davis & Sons, Guzman/Hoffman/Baldwin |
| 7 | 5 | 48.9 | Gardner/Robinson/Lawrence, Blake & Sons, Henderson/Ramirez/Lewis, Garcia-James, Abbott-Munoz |
| 14 | 5 | 32.8 | Blair PLC, Dudley Group, Arnold Ltd, Mcclure/Ward/Lee, Williams & Sons |
| 19 | 5 | 47.0 | Galloway-Wyatt, James Group, Flowers/Martin/Kelly, Adams/Zuniga/Wong, Reid/Ferguson/Sanchez |
| 23 | 5 | 28.9 | Gray-Mayo, Watts/Robinson/Nguyen, Perez Inc, Morales-Jones, Walter/Edwards/Rios |

Communities **7** and **14** match the two co-investment clusters from Q1 — the
community detection independently confirms the shared-portfolio grouping.

---

## UC2 — Cross-Border Enterprise, Segment & Exposure View

### 6. Total exposure of enterprise EN001 broken down by jurisdiction and currency.

```cypher
MATCH (en:Enterprise {id:'EN001'})<-[:PART_OF]-(le:LegalEntity)-[:HAS_EXPOSURE]->(f:Facility)
MATCH (le)-[:INCORPORATED_IN]->(c:Country)
RETURN c.name AS jurisdiction, f.currency AS currency,
       sum(f.amount_m) AS totalExposureM, count(f) AS facilities
ORDER BY totalExposureM DESC;
```

**Answer:** EN001 = **Patterson Group**. Top exposures:

| Jurisdiction | Currency | Exposure (m) | Facilities |
|---|---|--:|--:|
| Hong Kong | EUR | 1,456 | 4 |
| Luxembourg | ZAR | 1,201 | 4 |
| United Kingdom | EUR | 1,033 | 2 |
| Nigeria | ZAR | 698 | 2 |
| Hong Kong | ZAR | 580 | 1 |
| Luxembourg | GBP | 545 | 1 |
| Hong Kong | GBP | 536 | 1 |
| United States | EUR | 471 | 1 |
| Luxembourg | EUR | 450 | 2 |
| Cayman Islands | USD | 226 | 1 |
| United Kingdom | ZAR | 144 | 1 |
| Singapore | GBP | 65 | 1 |

Highly cross-border and multi-currency — concentration in Hong Kong (EUR) and Luxembourg (ZAR).

---

### 7. Cross-border legal-entity hierarchy for the largest enterprise.

```cypher
MATCH (en:Enterprise)<-[:PART_OF]-(le:LegalEntity)
WITH en, count(le) AS entities ORDER BY entities DESC LIMIT 1
MATCH (en)<-[:PART_OF]-(le:LegalEntity)-[:INCORPORATED_IN]->(c:Country)
OPTIONAL MATCH (parent:LegalEntity)-[:PARENT_OF]->(le)
RETURN en.name AS enterprise, entities, le.id AS entity, le.name AS entityName,
       c.name AS country, parent.id AS parentEntity
ORDER BY country, entity;
```

**Answer:** Largest enterprise = **Garcia Group (EN005)** with **50 legal entities** spanning
Cayman Islands, Germany, Hong Kong, Kenya, Luxembourg and more. Most entities roll up to a
small set of intermediate holding companies — notably **LE0193** is the dominant parent
(top-of-house holdco), with secondary holdcos LE0011, LE0190, LE0239, LE0153 forming the
sub-hierarchy. Sample:

| Entity | Name | Country | Parent |
|---|---|---|---|
| LE0086 | CO042 Holdings KY | Cayman Islands | LE0193 |
| LE0047 | CO022 Holdings DE | Germany | LE0193 |
| LE0165 | CO080 Holdings DE | Germany | LE0011 |
| LE0024 | CO012 Holdings HK | Hong Kong | LE0092 |
| LE0237 | CO118 Holdings KE | Kenya | LE0222 |

> Visualize the tree in Browser:
> ```cypher
> MATCH (en:Enterprise {id:'EN005'})<-[:PART_OF]-(le:LegalEntity)
> OPTIONAL MATCH path = (le)<-[:PARENT_OF*]-(:LegalEntity)
> RETURN le, path LIMIT 200;
> ```

---

### 8. Which legal entities have the highest systemic risk score?

```cypher
MATCH (le:LegalEntity)
RETURN le.id AS id, le.name AS name, round(le.riskScore,3) AS riskScore,
       le.exposureCommunity AS exposureCommunity
ORDER BY le.riskScore DESC LIMIT 10;
```

**Answer:**

| ID | Name | riskScore | exposureCommunity |
|---|---|--:|--:|
| LE0209 | CO103 Holdings MU | 1.778 | 235 |
| LE0104 | CO051 Holdings AE | 1.033 | 235 |
| LE0237 | CO118 Holdings KE | 0.882 | 235 |
| LE0131 | CO065 Holdings KE | 0.811 | 221 |
| LE0205 | CO101 Holdings KY | 0.777 | 221 |
| LE0091 | CO045 Holdings LU | 0.729 | 221 |
| LE0222 | CO110 Holdings DE | 0.711 | 221 |
| LE0160 | CO078 Holdings LU | 0.687 | 235 |

`LE0209` (Mauritius) is the clear systemic outlier (~1.8). Note the high-risk entities
cluster into exposure communities **235** and **221** — risk is concentrated, not scattered.

---

### 9. Is there a guarantee pathway connecting LE0001 and LE0050?

```cypher
MATCH p = shortestPath(
  (a:LegalEntity {id:'LE0001'})-[:GUARANTEES*..10]-(b:LegalEntity {id:'LE0050'}))
RETURN [n IN nodes(p) | n.id + ' (' + n.name + ')'] AS pathNodes, length(p) AS hops;
```

**Answer:** **No.** No guarantee pathway exists between LE0001 and LE0050 — both entities
have **zero** `GUARANTEES` edges, so they are not part of the guarantee network at all
(query returns no rows).

To show the feature working, here is a real multi-hop guarantee chain that *does* exist:

```cypher
MATCH p = shortestPath(
  (a:LegalEntity {id:'LE0032'})-[:GUARANTEES*..10]-(b:LegalEntity {id:'LE0066'}))
RETURN [n IN nodes(p) | n.id] AS path, length(p) AS hops;
```

→ `LE0032 → LE0070 → LE0156 → LE0176 → LE0141 → LE0066` (**5 hops**) — a chained
guarantee structure where credit support passes through four intermediaries.

---

### 10. Which legal entities cluster together across formal enterprise boundaries?

Uses the AI-lens `exposureCommunity`: communities whose members span **more than one**
Enterprise reveal correlated risk that the org chart hides.

```cypher
MATCH (le:LegalEntity)-[:PART_OF]->(en:Enterprise)
WITH le.exposureCommunity AS community, count(DISTINCT en) AS enterprises,
     collect(DISTINCT en.name) AS enterpriseNames, count(DISTINCT le) AS entities
WHERE enterprises > 1
RETURN community, enterprises, entities, enterpriseNames
ORDER BY enterprises DESC, entities DESC LIMIT 10;
```

**Answer:** Several exposure communities cut across enterprise boundaries:

| Community | # Enterprises | # Entities | Enterprises spanned |
|--:|--:|--:|---|
| 221 | 6 | 12 | Patterson, Carroll, Brown, Garcia, Farmer, Baker |
| 155 | 5 | 32 | Patterson, Brown, Garcia, Farmer, Baker |
| 181 | 4 | 22 | Patterson, Choi, Garcia, Farmer |
| 169 | 4 | 22 | Patterson, Carroll, Brown, Garcia |
| 226 | 4 | 20 | Choi, Farmer, Garrett, Baker |
| 151 | 3 | 33 | Garcia, Farmer, Garrett |

**Key insight:** Community **221** links 6 of the 8 enterprises (and contains several of the
highest-risk entities from Q8). These are entities the formal corporate structure treats as
separate but which the graph shows are economically correlated — the exact blind spot a
boundary-by-boundary exposure review would miss.

---

## Reproduce

These were run via the read-only `neo4j` MCP server. To run them yourself in Neo4j Browser,
connect to the same Aura instance and paste any block above. `SIMILAR_TO` and `CO_INVESTS_WITH`
are stored bidirectionally — keep the `a.id < b.id` guard (and `DISTINCT` where shown) to
avoid duplicate pairs.
