import type { TraversalResponse } from "@/lib/types/graph";
import { apiClient } from "./client";

export async function traverseEntity(
  entityId: string,
  depth: number = 1
): Promise<TraversalResponse> {
  return apiClient<TraversalResponse>(
    `/graph/traverse/${entityId}?depth=${depth}`
  );
}
