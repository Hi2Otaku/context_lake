"use client";

import { useMemo } from "react";
import {
  ReactFlow,
  Controls,
  Background,
  BackgroundVariant,
  MarkerType,
} from "@xyflow/react";
import type { Node, Edge } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useTheme } from "next-themes";

import { BlueprintNode } from "./blueprint-node";
import { getBlueprintColor } from "@/lib/utils/palette";
import { getLayoutedElements } from "@/lib/utils/layout-dagre";
import type { DataModelGraphResponse } from "@/lib/types/data-model";

// MUST be at module scope -- re-creating inside component causes React Flow
// to remount all nodes on every render (see RESEARCH.md anti-pattern warning)
const nodeTypes = { blueprint: BlueprintNode };

interface DataModelGraphProps {
  data: DataModelGraphResponse;
}

export function DataModelGraph({ data }: DataModelGraphProps) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const { nodes, edges } = useMemo(() => {
    // Transform API nodes to React Flow nodes
    const rfNodes: Node[] = data.nodes.map((n) => ({
      id: n.identifier,
      type: "blueprint" as const,
      position: { x: 0, y: 0 }, // dagre sets this
      data: {
        title: n.title,
        icon: n.icon,
        entityCount: n.entity_count,
        color: getBlueprintColor(n.identifier, isDark),
      },
    }));

    // Transform API edges to React Flow edges with labels and styling
    const rfEdges: Edge[] = data.edges.map((e) => ({
      id: e.relation_id,
      source: e.source,
      target: e.target,
      type: "smoothstep",
      label: `${e.title} \u2192 ${e.many ? "*" : "1"}`,
      labelShowBg: true,
      labelBgPadding: [8, 4] as [number, number],
      labelBgBorderRadius: 4,
      labelBgStyle: {
        fill: "var(--background)",
        fillOpacity: 0.9,
      },
      labelStyle: {
        fill: "var(--muted-foreground)",
        fontSize: 12,
      },
      style: {
        stroke: "var(--muted-foreground)",
        strokeWidth: 1.5,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: "var(--muted-foreground)",
      },
    }));

    // Apply dagre layout (TB = top-to-bottom hierarchical)
    return getLayoutedElements(rfNodes, rfEdges, "TB");
  }, [data, isDark]);

  return (
    <div className="h-[calc(100vh-48px)]" style={{ width: "100%" }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={true}
      >
        <Controls position="bottom-left" />
        <Background variant={BackgroundVariant.Dots} color="var(--border)" />
      </ReactFlow>
    </div>
  );
}
