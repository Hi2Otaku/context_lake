import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { searchEntities } from "@/lib/api/search";
import { semanticSearch } from "@/lib/api/search";
import type { SearchRequest, SemanticSearchRequest } from "@/lib/types/search";

export function useSearchEntities(request: SearchRequest) {
  return useInfiniteQuery({
    queryKey: ["search", request],
    queryFn: ({ pageParam }) =>
      searchEntities({ ...request, cursor: pageParam }),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) =>
      lastPage.has_more ? (lastPage.next_cursor ?? undefined) : undefined,
    enabled:
      !!request.query ||
      !!request.blueprint ||
      (request.filters && request.filters.length > 0) ||
      (!request.query && !request.blueprint && !request.filters),
  });
}

export function useSemanticSearch(
  query: string,
  options?: Omit<SemanticSearchRequest, "query">
) {
  return useQuery({
    queryKey: ["semantic-search", query, options],
    queryFn: () => semanticSearch({ query, ...options }),
    enabled: !!query,
  });
}
