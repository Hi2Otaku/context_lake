"use client";

import { useMemo, useState, useCallback, useEffect } from "react";
import {
  ReactFlow,
  Controls,
  Background,
  BackgroundVariant,
  MarkerType,
  MiniMap,
} from "@xyflow/react";
import type { Node, Edge, NodeMouseHandler } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useTheme } from "next-themes";

import { BlueprintNode } from "./blueprint-node";
import { BlueprintDetailPanel } from "./blueprint-detail-panel";
import { ColorLegend } from "./color-legend";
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

  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const handleNodeClick: NodeMouseHandler = useCallback((_event, node) => {
    setSelectedNodeId(node.id);
  }, []);

  const handlePaneClick = useCallback(() => {
    setSelectedNodeId(null);
  }, []);

  // Escape key to deselect
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelectedNodeId(null);
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, []);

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
      id: `${e.source}-${e.relation_id}-${e.target}`,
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

  // Sync selection state into React Flow nodes to avoid desync
  const nodesWithSelection = useMemo(
    () => nodes.map((n) => ({ ...n, selected: n.id === selectedNodeId })),
    [nodes, selectedNodeId]
  );

  // Find selected node data for the panel
  const selectedNode = selectedNodeId
    ? data.nodes.find((n) => n.identifier === selectedNodeId)
    : null;

  return (
    <div className="flex h-full w-full">
      <div className="relative flex-1 min-w-0">
        <ReactFlow
          nodes={nodesWithSelection}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable={true}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
        >
          <Controls position="bottom-left" />
          <MiniMap
            position="bottom-right"
            nodeColor={(node) => {
              const color = (node.data as { color?: { fill: string } }).color;
              return color?.fill ?? "var(--muted)";
            }}
            maskColor={isDark ? "rgba(20,20,20,0.6)" : "rgba(255,255,255,0.6)"}
            style={{ borderRadius: "var(--radius)" }}
          />
          <Background variant={BackgroundVariant.Dots} color="var(--border)" />
        </ReactFlow>
        <ColorLegend
          items={data.nodes.map((n) => ({ identifier: n.identifier, title: n.title }))}
          isDark={isDark}
        />
      </div>
      {selectedNodeId && selectedNode && (
        <div className="w-[400px] flex-shrink-0 border-l border-border bg-card motion-safe:transition-all motion-safe:duration-200 overflow-hidden">
          <BlueprintDetailPanel
            identifier={selectedNodeId}
            entityCount={selectedNode.entity_count}
            onClose={() => setSelectedNodeId(null)}
          />
        </div>
      )}
    </div>
  );
}
