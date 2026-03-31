"use client";

import { Info, AlertTriangle } from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

interface ProvenanceBadgeProps {
  source: string;
  sourceType: string;
  writtenAt: string;
  hasConflicts: boolean;
  onClick: () => void;
  expanded: boolean;
}

function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function ProvenanceBadge({
  source,
  sourceType,
  writtenAt,
  hasConflicts,
  onClick,
  expanded,
}: ProvenanceBadgeProps) {
  const Icon = hasConflicts ? AlertTriangle : Info;
  const iconClass = hasConflicts
    ? "h-3 w-3 text-yellow-500"
    : "h-3 w-3 text-muted-foreground";

  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <button
            type="button"
            onClick={onClick}
            className="inline-flex cursor-pointer items-center rounded p-0.5 hover:bg-muted"
            aria-expanded={expanded}
            aria-label={`Provenance: ${sourceType}/${source}`}
          />
        }
      >
        <Icon className={iconClass} />
      </TooltipTrigger>
      <TooltipContent>
        <div className="text-xs">
          <div>Source: {sourceType}/{source}</div>
          <div>Updated: {formatDate(writtenAt)}</div>
          {hasConflicts && (
            <div className="text-yellow-400 mt-0.5">Has resolved conflicts</div>
          )}
        </div>
      </TooltipContent>
    </Tooltip>
  );
}
