import type { BlueprintResponse } from "@/lib/types/blueprint";
import type { PaginatedResponse } from "@/lib/types/pagination";
import { apiClient } from "./client";

export async function listBlueprints(
  cursor?: string,
  limit?: number
): Promise<PaginatedResponse<BlueprintResponse>> {
  const params = new URLSearchParams();
  if (cursor) params.set("cursor", cursor);
  if (limit) params.set("limit", String(limit));
  const qs = params.toString();
  return apiClient<PaginatedResponse<BlueprintResponse>>(
    `/blueprints${qs ? `?${qs}` : ""}`
  );
}

export async function getBlueprint(id: string): Promise<BlueprintResponse> {
  return apiClient<BlueprintResponse>(`/blueprints/${id}`);
}
