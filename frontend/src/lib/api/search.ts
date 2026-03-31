import type { EntityResponse } from "@/lib/types/entity";
import type { PaginatedResponse } from "@/lib/types/pagination";
import type { SearchRequest, SemanticSearchRequest, SemanticSearchResponse } from "@/lib/types/search";
import { apiClient } from "./client";

export async function searchEntities(
  request: SearchRequest
): Promise<PaginatedResponse<EntityResponse>> {
  return apiClient<PaginatedResponse<EntityResponse>>("/entities/search", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function semanticSearch(
  request: SemanticSearchRequest
): Promise<SemanticSearchResponse> {
  return apiClient<SemanticSearchResponse>("/entities/semantic-search", {
    method: "POST",
    body: JSON.stringify(request),
  });
}
