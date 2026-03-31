import { useQuery } from "@tanstack/react-query";
import { listRelations } from "@/lib/api/relations";

export function useRelations(entityId: string) {
  return useQuery({
    queryKey: ["relations", entityId],
    queryFn: () => listRelations(entityId),
    enabled: !!entityId,
  });
}
