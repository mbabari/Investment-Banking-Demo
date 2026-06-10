# Web demo (Next.js + Neo4j NVL)

A polished, interactive view of the graph for the close of the demo. Two views
(UC1 ownership/influence, UC2 cross-border exposure) with an "AI lens" toggle
that colours by community and sizes by Graph Data Science scores.

## Run locally

```bash
cd web
npm install
cp .env.local.example .env.local   # fill in the same Aura credentials
npm run dev                          # http://localhost:3000
```

The graph is read server-side in `app/api/graph/route.ts` using the driver in
`lib/neo4j.ts`; credentials never reach the browser.

## How it works

- `lib/queries.ts` - the UC1 / UC2 Cypher (triple form) and colour palettes.
- `app/api/graph/route.ts` - runs Cypher on Aura, dedupes nodes/relationships,
  and applies AI-lens styling (community colour + score-based size).
- `components/GraphView.tsx` - renders with `@neo4j-nvl/react` (client only).
- `app/page.tsx` - view switcher, AI-lens toggle, legend and stats.

## Deploy to Vercel

1. Push the repo to GitHub.
2. In Vercel, import the repo and set the **Root Directory** to `web`.
3. Add environment variables `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`,
   `NEO4J_DATABASE` (Production + Preview). Do not commit them.
4. Deploy.
