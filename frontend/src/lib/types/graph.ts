export interface TraversalNode {
  pg_id: string;
  title: string;
  identifier: string;
  blueprint_id: string;
  depth: number;
}

export interface TraversalResponse {
  start_entity_id: string;
  depth: number;
  nodes: TraversalNode[];
}
