export interface BlueprintProperty {
  type: "string" | "number" | "boolean" | "array" | "object";
  title: string;
  description?: string;
  format?: "url" | "email" | "datetime" | "markdown" | "user" | "team";
  enum?: string[];
  default?: unknown;
}

export interface BlueprintRelation {
  target: string;
  many: boolean;
  required: boolean;
  title: string;
  on_delete?: string;
  reverse_name?: string | null;
}

export interface BlueprintSchema {
  properties: Record<string, BlueprintProperty>;
  required: string[];
}

export interface BlueprintResponse {
  identifier: string;
  title: string;
  icon: string | null;
  description: string | null;
  schema: BlueprintSchema;
  relations: Record<string, BlueprintRelation>;
  mirror_properties: Record<string, unknown>;
  calculation_properties: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}
