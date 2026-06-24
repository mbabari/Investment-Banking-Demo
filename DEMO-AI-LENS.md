# Demo guide — with and without the AI lens

This guide walks the Investment Banking graph demo **twice**: first as a **plain graph**
(AI lens off) to show what Neo4j does out of the box, then **with the AI lens on** to show
what Graph Data Science (GDS) adds on top. Run the same two use cases both times so the
audience sees exactly what the AI layer contributes.

- Full session run sheet: [`DEMO.md`](DEMO.md)
- Requirement-by-requirement answers: [`USE-CASE-ANSWERS.md`](USE-CASE-ANSWERS.md)
- Live worked Q&A: [`mcp/qa-cookbook.md`](mcp/qa-cookbook.md)
- All data is synthetic, on Aura.

---

## What "the AI lens" actually is

The base graph stores **facts** — who owns what, who guarantees whom, where entities are
incorporated. The **AI lens** is a set of Graph Data Science algorithms that run over those
facts and write new properties/edges back onto the nodes:

| AI-lens output | Algorithm | Written onto | Meaning |
|---|---|---|---|
| `influenceScore` | PageRank | UC1 nodes | How influential / central an entity is |
| `betweenness` | Betweenness centrality | UC1 nodes | Bridges between otherwise separate groups |
| `communityId` | Louvain | `Sponsor` | Sponsor ecosystem / cluster |
| `SIMILAR_TO {score}` | Node Similarity | `Sponsor`→`Sponsor` | **Inferred** relationship that isn't declared |
| `riskScore` | Weighted PageRank | `LegalEntity` | Systemic importance by connectivity + exposure |
| `exposureCommunity` | Louvain | `LegalEntity` | Risk cluster that can cross enterprise boundaries |

**Key framing:** without the lens you can *traverse* and *answer* questions. With the lens the
graph *ranks, clusters and infers* — it tells you where to look.

---

## How to toggle the lens

| Surface | Lens OFF | Lens ON |
|---|---|---|
| **Web app** (http://localhost:3000) | "AI Lens" toggle **off** | "AI Lens" toggle **on** (colour = community, size = score, dashed = inferred) |
| **Cypher / Browser** | Run the plain traversal queries | Add `WHERE n.influenceScore IS NOT NULL` etc. to read the scores |
| **One-time prep** | — | Scores must exist: run `python scripts/load_to_aura.py` or `cypher/05_gds_ai_lens.cypher` once |

> The scores are already loaded on the demo Aura instance. You only re-run
> `cypher/05_gds_ai_lens.cypher` if you reload the data.

---

# Part A — Demo WITHOUT the AI lens (the base graph)

Goal: prove the data model alone solves problems a relational model struggles with —
many-to-many ownership, multiple relationship types, and multi-hop traversal.

## Setup
1. `cd web && npm run dev` → open http://localhost:3000
2. Leave the **AI Lens** toggle **OFF**.
3. Have the Aura **Query** tab open for live Cypher.

## A1 — UC1 ownership & influence (base graph)

**Web app (UC1 view, lens off):** every edge is a real relationship — ownership,
co-investment, board seats. Drag a sponsor; show one company held by several funds *and* a
co-investment vehicle (many-to-many, same entity in multiple roles).

**Live Cypher — many-to-many ownership on one company:**

```cypher
MATCH (owner)-[r:OWNS_PCT|HOLDS_PCT]->(c:Company {id:'CO001'})
RETURN owner, r, c;
```

**Live Cypher — indirect link: two sponsors sharing a portfolio company:**

```cypher
MATCH (s1:Sponsor)-[:MANAGES|PARTICIPATES_IN]->()-[:OWNS_PCT|HOLDS_PCT]->(c:Company)
            <-[:OWNS_PCT|HOLDS_PCT]-()<-[:MANAGES|PARTICIPATES_IN]-(s2:Sponsor)
WHERE s1.id < s2.id
RETURN s1.name AS sponsorA, s2.name AS sponsorB,
       count(DISTINCT c) AS sharedCompanies
ORDER BY sharedCompanies DESC LIMIT 10;
```

**Say:** "All real, declared relationships. The graph already lets me hop across direct and
indirect connections in one query — but I still have to *know what to ask*."

## A2 — UC2 cross-border exposure (base graph)

**Web app (UC2 view, lens off):** one client group, legal entities across jurisdictions,
guarantee chains visible as edges.

**Live Cypher — unified enterprise across countries (Farmer Group, EN006):**

```cypher
MATCH p = (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:INCORPORATED_IN]->(:Country)
RETURN p;
```

**Live Cypher — exposure by jurisdiction & currency:**

```cypher
MATCH (e:Enterprise {id:'EN006'})<-[:PART_OF]-(l:LegalEntity)-[:HAS_EXPOSURE]->(f:Facility)
MATCH (l)-[:INCORPORATED_IN]->(c:Country)
RETURN c.name AS jurisdiction, f.currency AS ccy,
       round(sum(f.amount_m)) AS exposure_m, count(f) AS facilities
ORDER BY exposure_m DESC;
```

**Live Cypher — a guarantee pathway between two entities:**

```cypher
MATCH p = shortestPath((:LegalEntity {id:'LE0032'})-[:GUARANTEES*..10]-(:LegalEntity {id:'LE0066'}))
RETURN [n IN nodes(p) | n.id] AS path, length(p) AS hops;
```

**Say:** "One consistent legal-entity anchor, aggregated any way I like — jurisdiction,
segment, currency — without restructuring the data."

**End of Part A takeaway:** the graph unifies the data and answers connected questions
that are painful in tables. *But the user still has to know which entity matters.*

---

# Part B — Demo WITH the AI lens (GDS on top)

Goal: the graph now tells you **where to look** — ranking importance, clustering hidden
groups, and inferring relationships that were never declared. Re-run the **same** two views.

## Setup
- Same web app; flip the **AI Lens** toggle **ON**.

## B1 — UC1 with the lens

**Web app (UC1, lens on):** colour = sponsor **ecosystem** (Louvain found 5), node size =
**influence** (PageRank), dashed edges = **`SIMILAR_TO`** (AI-inferred, not declared).

**Inferred relationships — the deal-origination hook:**

```cypher
MATCH (a:Sponsor)-[s:SIMILAR_TO]->(b:Sponsor)
WHERE a.id < b.id AND NOT (a)-[:CO_INVESTS_WITH]-(b)
RETURN a.name AS sponsorA, b.name AS sponsorB, round(s.score,3) AS similarity
ORDER BY similarity DESC LIMIT 10;
```

**Most influential entities + structural bridges:**

```cypher
MATCH (n) WHERE n.influenceScore IS NOT NULL
RETURN labels(n)[0] AS type, n.name AS name,
       round(n.influenceScore,4) AS influenceScore,
       round(coalesce(n.betweenness,0),2) AS betweenness
ORDER BY n.influenceScore DESC LIMIT 12;
```

**Sponsor ecosystems (communities):**

```cypher
MATCH (s:Sponsor)
RETURN s.communityId AS ecosystem, count(*) AS sponsors, collect(s.name)[0..6] AS members
ORDER BY sponsors DESC;
```

**Say:** "Same graph, but now it ranks who matters, groups the ecosystems, and *suggests
relationships we should know about* — that dashed line is a lead the data implied but nobody
recorded."

## B2 — UC2 with the lens

**Web app (UC2, lens on):** node size = **systemic risk score**, colour = **exposure
community** — clusters that cut across the formal org chart.

**Highest systemic-risk entities:**

```cypher
MATCH (le:LegalEntity)
RETURN le.id AS id, le.name AS name, round(le.riskScore,3) AS riskScore,
       le.exposureCommunity AS exposureCommunity
ORDER BY le.riskScore DESC LIMIT 10;
```

**Risk clusters that cross enterprise boundaries (hidden exposure):**

```cypher
MATCH (le:LegalEntity)-[:PART_OF]->(en:Enterprise)
WITH le.exposureCommunity AS community, count(DISTINCT en) AS enterprises,
     collect(DISTINCT en.name) AS spanned, count(DISTINCT le) AS entities
WHERE enterprises > 1
RETURN community, enterprises, entities, spanned
ORDER BY enterprises DESC LIMIT 10;
```

**Say:** "The lens scored systemic risk by connectivity, and the clusters it found don't
respect our enterprise boundaries — that's exposure a boundary-by-boundary review misses."

## B3 — The flagship payoff (ties it together)

Start from one entity and let the lens reveal what's buried inside it:

```cypher
// Farmer Group (EN006): 37 entities, 12 jurisdictions, anchored at LE0161
MATCH p = (root:LegalEntity {id:'LE0161'})-[:PARENT_OF*]->(child:LegalEntity)
OPTIONAL MATCH (child)-[:INCORPORATED_IN]->(c:Country)
RETURN p, c.name AS country;
```

Then: *"Within Farmer Group, which entities score highest on risk?"* → **LE0209** (Mauritius)
and **LE0104** (UAE) — the two highest-risk entities in the whole book, buried several layers
down, offshore, inside what looked like a single client.

**Punchline:** without the lens you can *see* the structure; with the lens the graph
*points at the risk*.

---

# Side-by-side: what the lens changes

| Question | Without AI lens | With AI lens |
|---|---|---|
| Who matters most? | You read the structure and judge | `influenceScore` / `riskScore` rank it for you |
| What groups exist? | Only formal hierarchies (`PART_OF`, ownership) | `communityId` / `exposureCommunity` surface emergent clusters |
| What relationships are missing? | Only what's declared | `SIMILAR_TO` infers likely-but-undeclared links |
| Where is hidden exposure? | Trace guarantees by hand | Cross-boundary risk communities highlight it |
| Visual cue | Plain nodes & edges | Size = score, colour = community, dashed = inferred |

---

# The LLM-on-graph layer (works in both modes)

With the `neo4j` MCP server connected (Cursor / Claude Desktop, see [`mcp/README.md`](mcp/README.md)),
ask in plain English and the model writes + runs the Cypher:

- **Base graph:** *"Is there a guarantee pathway between LE0032 and LE0066?"*
- **AI lens:** *"Which legal entities have the highest systemic risk, and why?"*

Answers are grounded in the graph and traceable (the model shows the Cypher it ran) —
read-only, so it's safe to demo live.

---

# Quick reference

| Step | Without lens | With lens |
|---|---|---|
| Web app | Toggle OFF | Toggle ON |
| UC1 focus | Many-to-many ownership, indirect links | Influence ranking, ecosystems, inferred `SIMILAR_TO` |
| UC2 focus | Unified cross-border view, exposure totals | Risk scoring, cross-boundary risk clusters |
| Cypher packs | `cypher/03_uc1_ownership.cypher`, `cypher/04_uc2_exposure.cypher` | `cypher/05_gds_ai_lens.cypher` + score read-backs |
| One-liner | "The graph unifies and connects the data" | "The graph ranks, clusters and infers — it tells you where to look" |
