export interface ProvenanceInfo {
  source_connector_id: string;
  source_connector_type: string;
  written_at: string;
  has_conflicts: boolean;
}

export interface ProvenanceRecord {
  id: string;
  entity_id: string;
  property_key: string;
  source_connector_id: string;
  source_connector_type: string;
  sync_run_id: string | null;
  value_written: unknown;
  previous_value: unknown;
  is_current: boolean;
  conflict_resolution: string | null;
  written_at: string;
}

export type ProvenanceMap = Record<string, ProvenanceInfo>;
