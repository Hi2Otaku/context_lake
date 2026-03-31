import type { EntityResponse } from "./entity";

export interface SearchRequest {
  query?: string;
  blueprint?: string;
  filters?: Array<{
    field: string;
    operator: "eq" | "neq" | "contains" | "gt" | "lt" | "in";
    value: unknown;
  }>;
  cursor?: string;
  limit?: number;
}

export interface SemanticSearchRequest {
  query: string;
  blueprint_id?: string;
  limit?: number;
  min_score?: number;
}

export interface SemanticSearchResult {
  entity: EntityResponse;
  score: number;
}

export interface SemanticSearchResponse {
  items: SemanticSearchResult[];
  query: string;
}
