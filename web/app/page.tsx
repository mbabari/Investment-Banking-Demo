"use client";

import { useEffect, useState } from "react";
import GraphView, { GraphNode, GraphRel } from "@/components/GraphView";

type View = "uc1" | "uc2";

const VIEWS: { id: View; name: string; desc: string }[] = [
  {
    id: "uc1",
    name: "UC1 - Ownership & Influence",
    desc: "Sponsors, funds, vehicles, companies and the relationships between them.",
  },
  {
    id: "uc2",
    name: "UC2 - Cross-Border Exposure",
    desc: "Legal entities across jurisdictions, enterprises and guarantee exposure.",
  },
];

const LEGENDS: Record<View, { color: string; label: string }[]> = {
  uc1: [
    { color: "#E8743B", label: "Sponsor" },
    { color: "#19A979", label: "Fund" },
    { color: "#945ECF", label: "Vehicle" },
    { color: "#1F77B4", label: "Company" },
    { color: "#BF399E", label: "Person" },
  ],
  uc2: [
    { color: "#E8743B", label: "Enterprise" },
    { color: "#1F77B4", label: "Legal Entity" },
    { color: "#19A979", label: "Country" },
    { color: "#D62728", label: "Facility" },
  ],
};

export default function Home() {
  const [view, setView] = useState<View>("uc1");
  const [lens, setLens] = useState(false);
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [rels, setRels] = useState<GraphRel[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetch(`/api/graph?view=${view}&lens=${lens}`)
      .then(async (r) => {
        if (!r.ok) throw new Error((await r.json()).error || "request failed");
        return r.json();
      })
      .then((data) => {
        if (cancelled) return;
        setNodes(data.nodes);
        setRels(data.relationships);
      })
      .catch((e) => !cancelled && setError(String(e.message || e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [view, lens]);

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>Investment Banking Graph Demo</h1>
        <div className="subtitle">
          Relationship & exposure intelligence on Neo4j Aura
        </div>

        <div className="section-label">Use case</div>
        {VIEWS.map((v) => (
          <button
            key={v.id}
            className={`view-btn ${view === v.id ? "active" : ""}`}
            onClick={() => setView(v.id)}
          >
            <span className="name">{v.name}</span>
            <span className="desc">{v.desc}</span>
          </button>
        ))}

        <div className="section-label">AI lens (Graph Data Science)</div>
        <div
          className={`lens-toggle ${lens ? "on" : ""}`}
          onClick={() => setLens((x) => !x)}
        >
          <div>
            <div style={{ fontSize: 13, fontWeight: 600 }}>
              {lens ? "On" : "Off"}
            </div>
            <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 3 }}>
              {view === "uc1"
                ? "Colour by sponsor ecosystem, size by influence, show inferred links"
                : "Colour by emergent grouping, size by systemic risk score"}
            </div>
          </div>
          <div className={`switch ${lens ? "on" : ""}`} />
        </div>

        <div className="section-label">Legend</div>
        {lens ? (
          <div className="hint">
            Node colour = {view === "uc1" ? "sponsor ecosystem" : "emergent grouping"}{" "}
            (community detection). Node size ={" "}
            {view === "uc1" ? "influence (PageRank)" : "systemic risk score"}.
            {view === "uc1" && " Dashed-captioned SIMILAR_TO links are AI-inferred relationships."}
          </div>
        ) : (
          LEGENDS[view].map((l) => (
            <div className="legend-item" key={l.label}>
              <span className="legend-dot" style={{ background: l.color }} />
              {l.label}
            </div>
          ))
        )}

        <div className="section-label">Graph</div>
        <div className="stats">
          {nodes.length} nodes - {rels.length} relationships
        </div>
        <div className="hint">
          Scroll to zoom, drag to pan, drag nodes to reposition. Data is fully
          synthetic.
        </div>
      </aside>

      <main className="main">
        {loading && <div className="loading">Loading graph from Neo4j...</div>}
        {error && <div className="error-banner">Error: {error}</div>}
        <GraphView nodes={nodes} relationships={rels} />
      </main>
    </div>
  );
}
