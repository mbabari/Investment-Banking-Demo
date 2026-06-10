import { NextRequest, NextResponse } from "next/server";
import { Node as Neo4jNode, Relationship as Neo4jRel } from "neo4j-driver";
import { getDriver, DATABASE } from "@/lib/neo4j";
import {
  UC1_QUERY,
  UC1_LENS_EXTRA,
  UC2_QUERY,
  DEFAULT_ENTERPRISES,
  LABEL_COLORS,
  COMMUNITY_PALETTE,
} from "@/lib/queries";

export const dynamic = "force-dynamic";

type NvlNode = {
  id: string;
  caption: string;
  color: string;
  size: number;
  labels: string[];
};
type NvlRel = { id: string; from: string; to: string; caption: string };

function communityColor(community: number): string {
  const idx = ((community % COMMUNITY_PALETTE.length) + COMMUNITY_PALETTE.length) %
    COMMUNITY_PALETTE.length;
  return COMMUNITY_PALETTE[idx];
}

function nodeCaption(node: Neo4jNode): string {
  const p = node.properties as Record<string, unknown>;
  return String(p.name ?? p.id ?? p.code ?? p.type ?? (node.labels[0] || "?"));
}

function styleNode(node: Neo4jNode, lens: boolean): NvlNode {
  const label = node.labels[0] || "Unknown";
  const p = node.properties as Record<string, number | undefined>;
  let color = LABEL_COLORS[label] || "#888888";
  let size = 24;

  if (lens) {
    const community = p.communityId ?? p.exposureCommunity;
    if (community !== undefined && community !== null) {
      color = communityColor(Number(community));
    }
    const score = p.influenceScore ?? p.riskScore;
    if (score !== undefined && score !== null) {
      size = 18 + Math.min(60, Number(score) * 22);
    }
  }

  return {
    id: node.elementId,
    caption: nodeCaption(node),
    color,
    size,
    labels: node.labels,
  };
}

export async function GET(req: NextRequest) {
  const view = req.nextUrl.searchParams.get("view") === "uc2" ? "uc2" : "uc1";
  const lens = req.nextUrl.searchParams.get("lens") === "true";

  const query =
    view === "uc1" ? UC1_QUERY + (lens ? UC1_LENS_EXTRA : "") : UC2_QUERY;
  const params = view === "uc2" ? { enterprises: DEFAULT_ENTERPRISES } : {};

  const driver = getDriver();
  try {
    const { records } = await driver.executeQuery(query, params, {
      database: DATABASE,
    });

    const nodes = new Map<string, NvlNode>();
    const rels = new Map<string, NvlRel>();

    for (const rec of records) {
      const s = rec.get("s") as Neo4jNode;
      const t = rec.get("t") as Neo4jNode;
      const r = rec.get("r") as Neo4jRel;
      if (s && !nodes.has(s.elementId)) nodes.set(s.elementId, styleNode(s, lens));
      if (t && !nodes.has(t.elementId)) nodes.set(t.elementId, styleNode(t, lens));
      if (r && !rels.has(r.elementId)) {
        const caption =
          r.type === "OWNS_PCT" || r.type === "HOLDS_PCT"
            ? `${r.type} ${(r.properties as { pct?: number }).pct ?? ""}%`
            : r.type === "SIMILAR_TO"
            ? `~${((r.properties as { score?: number }).score ?? 0).toFixed?.(2) ?? ""}`
            : r.type;
        rels.set(r.elementId, {
          id: r.elementId,
          from: r.startNodeElementId,
          to: r.endNodeElementId,
          caption,
        });
      }
    }

    return NextResponse.json({
      view,
      lens,
      nodes: Array.from(nodes.values()),
      relationships: Array.from(rels.values()),
    });
  } catch (err) {
    console.error(err);
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "query failed" },
      { status: 500 }
    );
  }
}
