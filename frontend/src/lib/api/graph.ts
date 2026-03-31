import type { DataModelGraphResponse } from "@/lib/types/data-model";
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

export async function fetchDataModelGraph(): Promise<DataModelGraphResponse> {
  return apiClient<DataModelGraphResponse>("/blueprints/graph");
}
