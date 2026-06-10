# Demo run sheet

A 45-minute flow for the introductory session. Same Neo4j graph, two use cases,
building from a simple visual to natural-language Q&A on top of the graph.
Everything uses fully synthetic data on Aura.

## Use cases shown

- **UC1 - Ownership, Influence & Relationship Intelligence:** complex many-to-many
  ownership, co-investment, non-obvious indirect connections, and an AI lens that
  finds sponsor ecosystems, ranks influence, and infers missing relationships.
- **UC2 - Cross-Border Enterprise, Segment & Exposure View:** legal entities across
  jurisdictions unified under enterprises, multiple overlapping views, guarantee
  exposure pathways, and AI-driven systemic risk scoring.

## Surfaces (pick based on audience)

| Surface | Use for | URL / location |
|---------|---------|----------------|
| Web app (Next.js + NVL) | Visual hook, exec-friendly | `cd web && npm run dev` -> http://localhost:3000 |
| Browser / Bloom | Live Cypher, "it's real data" | Aura console -> Query / Explore |
| Claude + Neo4j MCP | The LLM-on-graph moment | Cursor / Claude Desktop |
| Notebook | Data-science depth | `notebooks/ai_lens.ipynb` |

## Setup (do before the call)

1. `cd web && npm install && npm run dev` then open http://localhost:3000
2. Open the Aura instance in the console (Query tab) for live Cypher.
3. Confirm the Neo4j MCP server is connected in Claude/Cursor (see `mcp/README.md`).
4. Make sure data is loaded: `python scripts/load_to_aura.py` (only needed once).

## The flow

### 1. Frame it (2 min, no screen)
"You asked two things: surface complex ownership and influence, and get a single
cross-border exposure view. It's one Neo4j graph with two lenses. Then I'll show
how an LLM sits on top of it."

### 2. UC1 in the web app (8 min) - http://localhost:3000, UC1 view
- Lens **off**: every line is a real relationship (ownership, co-investment, board seats).
- Drag a Sponsor node; show a company owned by several funds *and* a co-investment vehicle (many-to-many, multi-role).
- Lens **on**: colour = sponsor ecosystem (community detection found 5), size = influence (PageRank), dashed `SIMILAR_TO` links = AI-inferred relationships. This is the deal-origination hook.

### 3. UC2 in the web app (6 min) - click UC2
- Lens **off**: one client group, legal entities across jurisdictions, guarantee chains.
- Lens **on**: size = systemic risk score, colour = groupings that cross formal boundaries (hidden exposure).

### 4. Live queries in Browser / Bloom (8 min) - Aura console
Run 2-3 phrases from `bloom/perspectives.json`, for example:
- "Sponsors sharing a portfolio company"
- "Hidden exposure pathway between two entities"
Proves it is real, queryable data rather than a canned UI.

### 5. The LLM moment - Claude + MCP (8 min)
Ask in plain English:
- "Which sponsors co-invest the most, and in which companies?"
- "Is there a guarantee pathway between LE0001 and LE0050?"
The model writes Cypher, runs it on the graph, and answers with traceable
results. This is the LLM-on-graph pattern, and it is read-only so it's safe.

### 6. Depth for technical stakeholders (5 min, optional)
Open `notebooks/ai_lens.ipynb` and show the GDS algorithms and charts.

### 7. Close (3 min)
- Community Edition supports learning and pilots; this lens, scale and security
  are the Enterprise / Aura conversation.
- Propose a first pilot scoped to the customer's own data and top questions.

## If you only have 10 minutes

Web app UC1 (lens off -> on) -> switch to UC2 (lens on) -> one Claude question.
That alone lands the story.

## Talking points to keep handy

- "The relationships are the asset - the graph stores how entities connect, which
  is exactly what influence, ownership and exposure are."
- "GraphRAG / LLM answers are grounded and traceable, which matters for audit in CIB."
- "We extend the dataset in stages - model the questions that matter first, then iterate."
- "All data here is synthetic but modelled on real CIB structures."
