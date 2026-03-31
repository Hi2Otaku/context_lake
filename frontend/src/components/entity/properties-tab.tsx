"use client";

import { PropertyRenderer } from "./property-renderer";
import type { BlueprintProperty } from "@/lib/types/blueprint";

interface PropertiesTabProps {
  properties: Record<string, unknown>;
  schema: Record<string, BlueprintProperty>;
}

export function PropertiesTab({ properties, schema }: PropertiesTabProps) {
  const entries = Object.entries(properties).filter(
    ([, value]) => value !== null && value !== undefined
  );

  if (entries.length === 0) {
    return (
      <div className="rounded-lg border p-8 text-center">
        <h3 className="text-lg font-semibold">No properties</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          This entity has no properties to display.
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      {entries.map(([key, value]) => {
        const propSchema = schema[key];
        const label = propSchema?.title || key;

        return (
          <div key={key} className="space-y-1">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="text-sm">
              <PropertyRenderer value={value} propertySchema={propSchema} />
            </dd>
          </div>
        );
      })}
    </div>
  );
}
