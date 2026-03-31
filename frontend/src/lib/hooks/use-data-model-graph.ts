import { useQuery } from "@tanstack/react-query";
import { fetchDataModelGraph } from "@/lib/api/graph";

export function useDataModelGraph() {
  return useQuery({
    queryKey: ["dataModelGraph"],
    queryFn: fetchDataModelGraph,
    staleTime: 30_000,
  });
}
