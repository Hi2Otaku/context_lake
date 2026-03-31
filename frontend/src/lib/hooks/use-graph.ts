import { useQuery } from "@tanstack/react-query";
import { traverseEntity } from "@/lib/api/graph";

export function useTraversal(entityId: string, depth: number = 1) {
  return useQuery({
    queryKey: ["traversal", entityId, depth],
    queryFn: () => traverseEntity(entityId, depth),
    enabled: !!entityId,
  });
}
