"use client";

import dynamic from "next/dynamic";
import { useMemo } from "react";

// NVL touches the DOM/WebGL, so it must only load on the client.
const InteractiveNvlWrapper = dynamic(
  () => import("@neo4j-nvl/react").then((m) => m.InteractiveNvlWrapper),
  { ssr: false }
);

export type GraphNode = {
  id: string;
  caption: string;
  color: string;
  size: number;
  labels: string[];
};
export type GraphRel = { id: string; from: string; to: string; caption: string };

export default function GraphView({
  nodes,
  relationships,
}: {
  nodes: GraphNode[];
  relationships: GraphRel[];
}) {
  const nvlNodes = useMemo(
    () =>
      nodes.map((n) => ({
        id: n.id,
        caption: n.caption,
        color: n.color,
        size: n.size,
      })),
    [nodes]
  );

  const nvlRels = useMemo(
    () =>
      relationships.map((r) => ({
        id: r.id,
        from: r.from,
        to: r.to,
        caption: r.caption,
      })),
    [relationships]
  );

  return (
    <div style={{ width: "100%", height: "100%" }}>
      <InteractiveNvlWrapper
        nodes={nvlNodes}
        rels={nvlRels}
        nvlOptions={{
          initialZoom: 0.7,
          relationshipThreshold: 0.55,
        }}
        mouseEventCallbacks={{
          onZoom: true,
          onPan: true,
          onDrag: true,
        }}
      />
    </div>
  );
}
