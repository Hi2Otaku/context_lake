export interface DataModelNode {
  identifier: string;
  title: string;
  icon: string | null;
  description: string | null;
  entity_count: number;
}

export interface DataModelEdge {
  source: string;
  target: string;
  relation_id: string;
  title: string;
  many: boolean;
  required: boolean;
}

export interface DataModelGraphResponse {
  nodes: DataModelNode[];
  edges: DataModelEdge[];
}
