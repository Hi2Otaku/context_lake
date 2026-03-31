import type { RelationResponse } from "@/lib/types/relation";
import { apiClient } from "./client";

export async function listRelations(
  entityId: string
): Promise<RelationResponse[]> {
  return apiClient<RelationResponse[]>(`/entities/${entityId}/relations`);
}
