"use client";

import { ExternalLink, Mail } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { BlueprintProperty } from "@/lib/types/blueprint";

interface PropertyRendererProps {
  value: unknown;
  propertySchema?: BlueprintProperty;
}

function formatDatetime(value: string): string {
  try {
    return new Intl.DateTimeFormat("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    }).format(new Date(value));
  } catch {
    return String(value);
  }
}

function relativeTime(value: string): string {
  try {
    const now = Date.now();
    const then = new Date(value).getTime();
    const diffMs = now - then;
    const diffMin = Math.floor(diffMs / 60000);
    if (diffMin < 1) return "just now";
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHours = Math.floor(diffMin / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    const diffDays = Math.floor(diffHours / 24);
    if (diffDays < 30) return `${diffDays}d ago`;
    const diffMonths = Math.floor(diffDays / 30);
    return `${diffMonths}mo ago`;
  } catch {
    return "";
  }
}

function renderArray(value: unknown[]): React.ReactNode {
  const items = value.map((item) => String(item));
  if (items.length <= 3) {
    return <span>{items.join(", ")}</span>;
  }
  return (
    <ul className="list-disc pl-4 space-y-0.5">
      {items.map((item, i) => (
        <li key={i} className="text-sm">
          {item}
        </li>
      ))}
    </ul>
  );
}

export function PropertyRenderer({ value, propertySchema }: PropertyRendererProps) {
  if (value === null || value === undefined) {
    return <span className="text-muted-foreground italic">--</span>;
  }

  // Enum check (has enum list)
  if (propertySchema?.enum) {
    return <Badge variant="secondary">{String(value)}</Badge>;
  }

  const type = propertySchema?.type;
  const format = propertySchema?.format;

  // String types with formats
  if (type === "string" || typeof value === "string") {
    if (format === "url") {
      return (
        <a
          href={String(value)}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-foreground underline underline-offset-2 hover:opacity-80"
        >
          {String(value)}
          <ExternalLink className="h-3 w-3" />
        </a>
      );
    }

    if (format === "email") {
      return (
        <a
          href={`mailto:${String(value)}`}
          className="inline-flex items-center gap-1 text-foreground underline underline-offset-2 hover:opacity-80"
        >
          <Mail className="h-3 w-3" />
          {String(value)}
        </a>
      );
    }

    if (format === "datetime") {
      const formatted = formatDatetime(String(value));
      const relative = relativeTime(String(value));
      return (
        <Tooltip>
          <TooltipTrigger render={<span className="cursor-default" />}>
            {formatted}
          </TooltipTrigger>
          <TooltipContent>{relative}</TooltipContent>
        </Tooltip>
      );
    }

    if (format === "markdown") {
      return (
        <pre className="whitespace-pre-wrap font-mono text-sm bg-muted p-2 rounded">
          {String(value)}
        </pre>
      );
    }

    // user, team, or no format
    return <span>{String(value)}</span>;
  }

  if (type === "number" || typeof value === "number") {
    return <span className="font-mono text-right block">{String(value)}</span>;
  }

  if (type === "boolean" || typeof value === "boolean") {
    return <span>{value ? "Yes" : "No"}</span>;
  }

  if (type === "array" || Array.isArray(value)) {
    return renderArray(Array.isArray(value) ? value : [value]);
  }

  if (type === "object" || (typeof value === "object" && value !== null)) {
    return (
      <pre className="font-mono text-sm bg-muted p-2 rounded overflow-auto">
        <code>{JSON.stringify(value, null, 2)}</code>
      </pre>
    );
  }

  // Fallback
  return <span>{JSON.stringify(value)}</span>;
}
