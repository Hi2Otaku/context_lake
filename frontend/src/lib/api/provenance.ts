import type { ProvenanceMap, ProvenanceRecord } from "@/lib/types/provenance";
import { apiClient } from "./client";

export async function getProvenance(entityId: string): Promise<ProvenanceMap> {
  return apiClient<ProvenanceMap>(`/provenance/${entityId}`);
}

export async function getPropertyHistory(
  entityId: string,
  propertyKey: string
): Promise<ProvenanceRecord[]> {
  return apiClient<ProvenanceRecord[]>(
    `/provenance/${entityId}/${propertyKey}/history`
  );
}
