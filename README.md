# Investment Banking Demo

A Neo4j (Aura Graph Data Science) demo built to answer two investment-banking use cases:

- **UC1 - Ownership, Influence & Relationship Intelligence:** model complex many-to-many ownership and affiliation structures, traverse direct and indirect relationships, and use Graph Data Science to surface ecosystems, influence and inferred relationships.
- **UC2 - Cross-Border Enterprise, Segment & Exposure View:** connect legal entities across jurisdictions into a unified enterprise graph, support multiple overlapping views (region / business unit / grouping) without restructuring, and score exposure and risk by network connectivity.

The same connected synthetic graph powers both use cases: sponsors and funds own companies, which are legal entities incorporated across jurisdictions and carrying credit exposures.

See [DEMO.md](DEMO.md) for a 45-minute run sheet for the live session.

## What's in here

```
Investment-Banking-Demo/
  data/        generate_data.py + generated synthetic CSVs (safe to commit, no real data)
  cypher/      constraints, load, UC1/UC2 queries, GDS AI-lens
  scripts/     load_to_aura.py (loads CSVs into Aura via the driver)
  notebooks/   ai_lens.ipynb (Graph Data Science walkthrough + plots)
  bloom/       Bloom perspectives + saved search phrases for the live story
  mcp/         Neo4j MCP server setup so Claude can answer questions in natural language
  web/         Next.js + Neo4j Visualization Library (NVL) app, deployable to Vercel
```

## Prerequisites

- Python 3.10+
- Node.js 18+ and npm
- A running Neo4j Aura DS instance
- (Optional) [Neo4j Bloom](https://neo4j.com/product/bloom/) via Aura console for the visual story

## Setup

1. **Credentials.** Copy `.env.example` to `.env` and fill in your Aura connection details. `.env` is gitignored and must never be committed.

   ```bash
   cp .env.example .env
   ```

2. **Python environment.**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Generate synthetic data** (writes CSVs into `data/`):

   ```bash
   python data/generate_data.py
   ```

4. **Load into Aura** (creates constraints, loads nodes/relationships, runs the GDS AI-lens write-back):

   ```bash
   python scripts/load_to_aura.py
   ```

## Explore

- **Neo4j Browser / Bloom:** open your Aura instance and run the queries in `cypher/03_uc1_ownership.cypher` and `cypher/04_uc2_exposure.cypher`. Import `bloom/perspectives.json` for the guided visual story.
- **Notebook:** `jupyter lab notebooks/ai_lens.ipynb` to run the Graph Data Science algorithms interactively.
- **Natural language (Claude + MCP):** see `mcp/README.md` to wire up the official Neo4j MCP server and ask questions in plain English.
- **Web app:** see `web/README.md`.

```bash
cd web
npm install
cp .env.local.example .env.local   # fill in the same Aura credentials
npm run dev                          # http://localhost:3000
```

## Deploy (later)

The `web/` app is a standard Next.js app and deploys to Vercel. Set `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` and `NEO4J_DATABASE` as Vercel environment variables (do not commit them).

## Security

All credentials live in `.env` / `.env.local` / `.cursor/mcp.json`, which are gitignored. Only `*.example` files with placeholders are committed. The dataset is fully synthetic.
