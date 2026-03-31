import type { EntityResponse } from "@/lib/types/entity";
import type { PaginatedResponse } from "@/lib/types/pagination";
import { apiClient } from "./client";

export async function listEntities(
  blueprintId: string,
  cursor?: string,
  limit?: number
): Promise<PaginatedResponse<EntityResponse>> {
  const params = new URLSearchParams();
  if (cursor) params.set("cursor", cursor);
  if (limit) params.set("limit", String(limit));
  const qs = params.toString();
  return apiClient<PaginatedResponse<EntityResponse>>(
    `/blueprints/${blueprintId}/entities${qs ? `?${qs}` : ""}`
  );
}

export async function getEntity(
  blueprintId: string,
  identifier: string
): Promise<EntityResponse> {
  return apiClient<EntityResponse>(
    `/blueprints/${blueprintId}/entities/${identifier}`
  );
}
