"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { useTraversal } from "@/lib/hooks/use-graph";
import { Skeleton } from "@/components/ui/skeleton";
// TraversalNode type used indirectly via useTraversal response

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => <Skeleton className="h-[500px] w-full" />,
});

interface GraphTabProps {
  entityId: string;
  entityTitle: string;
  entityBlueprintId: string;
  entityIdentifier: string;
}

interface GraphNode {
  id: string;
  name: string;
  color: string;
  size: number;
  blueprint_id: string;
  identifier: string;
}

interface GraphLink {
  source: string;
  target: string;
}

interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

export function GraphTab({
  entityId,
  entityTitle,
  entityBlueprintId,
  entityIdentifier,
}: GraphTabProps) {
  const router = useRouter();
  const { resolvedTheme } = useTheme();
  const { data: traversal, isLoading } = useTraversal(entityId, 1);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 500 });

  const prefersReducedMotion =
    typeof window !== "undefined"
      ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
      : false;

  useEffect(() => {
    if (!containerRef.current) return;
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        setDimensions({
          width: entry.contentRect.width,
          height: 500,
        });
      }
    });
    resizeObserver.observe(containerRef.current);
    return () => resizeObserver.disconnect();
  }, []);

  const graphData: GraphData = useMemo(() => {
    if (!traversal) return { nodes: [], links: [] };

    const nodes: GraphNode[] = [];
    const links: GraphLink[] = [];
    const seen = new Set<string>();

    // Center node (current entity)
    nodes.push({
      id: entityId,
      name: entityTitle,
      color: "#3b82f6",
      size: 20,
      blueprint_id: entityBlueprintId,
      identifier: entityIdentifier,
    });
    seen.add(entityId);

    for (const node of traversal.nodes) {
      if (node.pg_id === entityId || seen.has(node.pg_id)) continue;
      seen.add(node.pg_id);

      nodes.push({
        id: node.pg_id,
        name: node.title,
        color: "#6b7280",
        size: 14,
        blueprint_id: node.blueprint_id,
        identifier: node.identifier,
      });

      links.push({
        source: entityId,
        target: node.pg_id,
      });
    }

    return { nodes, links };
  }, [traversal, entityId, entityTitle, entityBlueprintId, entityIdentifier]);

  const edgeColor = resolvedTheme === "dark" ? "#4b5563" : "#d1d5db";

  const handleNodeClick = useCallback(
    (node: GraphNode) => {
      router.push(`/catalog/${node.blueprint_id}/${node.identifier}`);
    },
    [router]
  );

  const nodeCanvasObject = useCallback(
    (node: GraphNode & { x?: number; y?: number }, ctx: CanvasRenderingContext2D) => {
      const x = node.x ?? 0;
      const y = node.y ?? 0;
      const size = node.size;

      // Draw circle
      ctx.beginPath();
      ctx.arc(x, y, size / 2, 0, 2 * Math.PI);
      ctx.fillStyle = node.color;
      ctx.fill();

      // Draw label
      const label =
        node.name.length > 20 ? node.name.slice(0, 20) + "..." : node.name;
      ctx.font = "11px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillStyle = resolvedTheme === "dark" ? "#e5e7eb" : "#374151";
      ctx.fillText(label, x, y + size / 2 + 2);
    },
    [resolvedTheme]
  );

  if (isLoading) {
    return <Skeleton className="h-[500px] w-full" />;
  }

  if (graphData.nodes.length <= 1) {
    return (
      <div className="rounded-lg border p-8 text-center">
        <h3 className="text-lg font-semibold">No connections</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          This entity has no related entities to visualize.
        </p>
      </div>
    );
  }

  return (
    <div ref={containerRef} className="w-full" style={{ height: 500 }}>
      <ForceGraph2D
        graphData={graphData}
        width={dimensions.width}
        height={dimensions.height}
        nodeCanvasObject={nodeCanvasObject as never}
        nodePointerAreaPaint={((node: GraphNode & { x?: number; y?: number }, color: string, ctx: CanvasRenderingContext2D) => {
          const x = node.x ?? 0;
          const y = node.y ?? 0;
          ctx.beginPath();
          ctx.arc(x, y, node.size / 2, 0, 2 * Math.PI);
          ctx.fillStyle = color;
          ctx.fill();
        }) as never}
        onNodeClick={handleNodeClick as never}
        linkColor={() => edgeColor}
        d3AlphaDecay={0.05}
        d3VelocityDecay={0.3}
        cooldownTicks={prefersReducedMotion ? 0 : 100}
        enableNodeDrag={!prefersReducedMotion}
      />
    </div>
  );
}
