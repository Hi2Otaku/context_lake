import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { listEntities } from "@/lib/api/entities";
import { getEntity } from "@/lib/api/entities";

export function useEntities(blueprintId: string, limit: number = 25) {
  return useInfiniteQuery({
    queryKey: ["entities", blueprintId],
    queryFn: ({ pageParam }) => listEntities(blueprintId, pageParam, limit),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) =>
      lastPage.has_more ? (lastPage.next_cursor ?? undefined) : undefined,
    enabled: !!blueprintId,
  });
}

export function useEntity(blueprintId: string, identifier: string) {
  return useQuery({
    queryKey: ["entity", blueprintId, identifier],
    queryFn: () => getEntity(blueprintId, identifier),
    enabled: !!blueprintId && !!identifier,
  });
}
