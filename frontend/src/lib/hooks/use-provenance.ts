import { useQuery } from "@tanstack/react-query";
import { getProvenance, getPropertyHistory } from "@/lib/api/provenance";

export function useProvenance(entityId: string) {
  return useQuery({
    queryKey: ["provenance", entityId],
    queryFn: () => getProvenance(entityId),
    enabled: !!entityId,
  });
}

export function usePropertyHistory(
  entityId: string,
  propertyKey: string,
  enabled = false
) {
  return useQuery({
    queryKey: ["provenance", entityId, propertyKey, "history"],
    queryFn: () => getPropertyHistory(entityId, propertyKey),
    enabled: enabled && !!entityId && !!propertyKey,
  });
}
