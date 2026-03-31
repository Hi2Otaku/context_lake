export interface EntityResponse {
  id: string;
  blueprint_id: string;
  identifier: string;
  title: string;
  owner: string[];
  properties: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}
