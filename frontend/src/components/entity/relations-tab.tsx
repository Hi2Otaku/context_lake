"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { useTraversal } from "@/lib/hooks/use-graph";
import { Skeleton } from "@/components/ui/skeleton";
import type { BlueprintRelation } from "@/lib/types/blueprint";
import type { TraversalNode } from "@/lib/types/graph";

interface RelationsTabProps {
  entityId: string;
  relations: Record<string, BlueprintRelation>;
}

export function RelationsTab({ entityId, relations }: RelationsTabProps) {
  const { data: traversal, isLoading } = useTraversal(entityId, 1);

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-8 w-full" />
        ))}
      </div>
    );
  }

  const neighbors = traversal?.nodes.filter((n) => n.depth > 0) ?? [];

  if (neighbors.length === 0) {
    return (
      <div className="rounded-lg border p-8 text-center">
        <h3 className="text-lg font-semibold">No relations</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          This entity has no relations to other catalog items.
        </p>
      </div>
    );
  }

  // Group neighbors by blueprint_id
  const grouped = new Map<string, TraversalNode[]>();
  for (const node of neighbors) {
    const key = node.blueprint_id;
    if (!grouped.has(key)) {
      grouped.set(key, []);
    }
    grouped.get(key)!.push(node);
  }

  return (
    <div className="space-y-6">
      {Array.from(grouped.entries()).map(([blueprintId, nodes]) => {
        // Find relation title from blueprint relations if available
        const relationEntry = Object.entries(relations).find(
          ([, rel]) => rel.target === blueprintId
        );
        const groupTitle = relationEntry?.[1]?.title || blueprintId;

        return (
          <div key={blueprintId} className="space-y-2">
            <h3 className="text-sm font-semibold">{groupTitle}</h3>
            <div className="space-y-1">
              {nodes.map((node) => (
                <Link
                  key={node.pg_id}
                  href={`/catalog/${node.blueprint_id}/${node.identifier}`}
                  className="flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-muted transition-colors"
                >
                  <span className="font-medium">{node.title}</span>
                  <Badge variant="secondary">{node.blueprint_id}</Badge>
                </Link>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
