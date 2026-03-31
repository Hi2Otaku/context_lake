"use client";

import { useState, useMemo } from "react";
import { PropertyRenderer } from "./property-renderer";
import { ProvenanceBadge } from "./provenance-badge";
import { PropertyHistory } from "./property-history";
import { useProvenance } from "@/lib/hooks/use-provenance";
import type { BlueprintProperty } from "@/lib/types/blueprint";
import type { ProvenanceInfo } from "@/lib/types/provenance";

interface PropertiesTabProps {
  properties: Record<string, unknown>;
  schema: Record<string, BlueprintProperty>;
  entityId: string;
}

export function PropertiesTab({
  properties,
  schema,
  entityId,
}: PropertiesTabProps) {
  const [expandedProperty, setExpandedProperty] = useState<string | null>(null);
  const [connectorFilter, setConnectorFilter] = useState<string | null>(null);

  const { data: provenance } = useProvenance(entityId);

  const connectorTypes: string[] = useMemo(() => {
    if (!provenance) return [] as string[];
    const types = new Set<string>();
    for (const info of Object.values(provenance) as ProvenanceInfo[]) {
      if (info.source_connector_type) {
        types.add(info.source_connector_type);
      }
    }
    return Array.from(types).sort();
  }, [provenance]);

  const entries = Object.entries(properties).filter(
    ([key, value]) => {
      if (value === null || value === undefined) return false;
      if (connectorFilter && provenance) {
        const info = provenance[key];
        if (!info || info.source_connector_type !== connectorFilter) return false;
      }
      return true;
    }
  );

  if (
    Object.values(properties).every((v) => v === null || v === undefined) ||
    Object.keys(properties).length === 0
  ) {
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
    <div className="space-y-4">
      {connectorTypes.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setConnectorFilter(null)}
            className={`rounded-full px-3 py-0.5 text-xs font-medium transition-colors ${
              connectorFilter === null
                ? "bg-primary text-primary-foreground"
                : "bg-muted text-muted-foreground hover:bg-muted/80"
            }`}
          >
            All
          </button>
          {connectorTypes.map((ct) => (
            <button
              key={ct}
              type="button"
              onClick={() =>
                setConnectorFilter(connectorFilter === ct ? null : ct)
              }
              className={`rounded-full px-3 py-0.5 text-xs font-medium transition-colors ${
                connectorFilter === ct
                  ? "bg-primary text-primary-foreground"
                  : "bg-muted text-muted-foreground hover:bg-muted/80"
              }`}
            >
              {ct}
            </button>
          ))}
        </div>
      )}

      {entries.length === 0 && connectorFilter ? (
        <div className="rounded-lg border p-6 text-center">
          <p className="text-sm text-muted-foreground">
            No properties from the &quot;{connectorFilter}&quot; connector.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {entries.map(([key, value]) => {
            const propSchema = schema[key];
            const label = propSchema?.title || key;
            const prov = provenance?.[key];
            const isExpanded = expandedProperty === key;

            return (
              <div key={key} className="space-y-1">
                <dt className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <span>{label}</span>
                  {prov && (
                    <ProvenanceBadge
                      source={prov.source_connector_id}
                      sourceType={prov.source_connector_type}
                      writtenAt={prov.written_at}
                      hasConflicts={prov.has_conflicts}
                      onClick={() =>
                        setExpandedProperty(isExpanded ? null : key)
                      }
                      expanded={isExpanded}
                    />
                  )}
                </dt>
                <dd className="text-sm">
                  <PropertyRenderer
                    value={value}
                    propertySchema={propSchema}
                  />
                </dd>
                {prov && (
                  <PropertyHistory
                    entityId={entityId}
                    propertyKey={key}
                    expanded={isExpanded}
                  />
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
