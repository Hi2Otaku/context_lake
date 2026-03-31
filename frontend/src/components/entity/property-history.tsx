"use client";

import { usePropertyHistory } from "@/lib/hooks/use-provenance";
import { Badge } from "@/components/ui/badge";

interface PropertyHistoryProps {
  entityId: string;
  propertyKey: string;
  expanded: boolean;
}

function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "--";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function PropertyHistory({
  entityId,
  propertyKey,
  expanded,
}: PropertyHistoryProps) {
  const { data: records, isLoading } = usePropertyHistory(
    entityId,
    propertyKey,
    expanded
  );

  if (!expanded) return null;

  if (isLoading) {
    return (
      <div className="ml-4 mt-1 text-xs text-muted-foreground">
        Loading history...
      </div>
    );
  }

  if (!records || records.length === 0) {
    return (
      <div className="ml-4 mt-1 text-xs text-muted-foreground">
        No history available
      </div>
    );
  }

  return (
    <div className="ml-4 mt-1 space-y-1.5 border-l-2 border-muted pl-3">
      {records.map((record) => (
        <div key={record.id} className="text-xs">
          <div className="flex items-center gap-2">
            <span className="font-medium text-muted-foreground">
              {record.source_connector_type}/{record.source_connector_id}
            </span>
            <span className="text-muted-foreground">
              {formatDate(record.written_at)}
            </span>
            {record.conflict_resolution && (
              <Badge variant="secondary" className="text-[10px] px-1 py-0">
                {record.conflict_resolution}
              </Badge>
            )}
            {record.is_current && (
              <Badge variant="default" className="text-[10px] px-1 py-0">
                current
              </Badge>
            )}
          </div>
          <div className="mt-0.5 text-muted-foreground">
            <span className="font-mono">{formatValue(record.value_written)}</span>
            {record.previous_value !== null &&
              record.previous_value !== undefined && (
                <span className="ml-1">
                  (was: <span className="font-mono">{formatValue(record.previous_value)}</span>)
                </span>
              )}
          </div>
        </div>
      ))}
    </div>
  );
}
