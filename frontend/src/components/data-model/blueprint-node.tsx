"use client";

import type { Node, NodeProps } from "@xyflow/react";
import { Handle, Position } from "@xyflow/react";
import { icons } from "lucide-react";
import { Badge } from "@/components/ui/badge";

// CRITICAL: Use `type` not `interface` for node data -- React Flow v12 requires this for generic inference
type BlueprintNodeData = {
  title: string;
  icon: string | null;
  entityCount: number;
  color: {
    fill: string;
    accent: string;
    border: string;
  };
};

export type BlueprintNodeType = Node<BlueprintNodeData, "blueprint">;

/** Renders a blueprint icon with emoji, Lucide icon, or first-letter fallback. */
function BlueprintIcon({
  icon,
  title,
  accentColor,
}: {
  icon: string | null;
  title: string;
  accentColor: string;
}) {
  // Check if it's an emoji (non-ASCII first char heuristic)
  if (icon && /^\p{Emoji}/u.test(icon)) {
    return <span className="text-xl">{icon}</span>;
  }

  // Check if it's a valid Lucide icon name (kebab-case -> PascalCase lookup)
  if (icon) {
    const pascalName = icon
      .split("-")
      .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
      .join("") as keyof typeof icons;
    const LucideIcon = icons[pascalName];
    if (LucideIcon) {
      return <LucideIcon className="h-5 w-5" style={{ color: accentColor }} />;
    }
  }

  // Fallback: first letter in colored circle
  return (
    <div
      className="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold text-white"
      style={{ backgroundColor: accentColor }}
    >
      {title.charAt(0).toUpperCase()}
    </div>
  );
}

/** Custom React Flow node for rendering a blueprint as a rounded rectangle card. */
export function BlueprintNode({
  data,
  selected,
}: NodeProps<BlueprintNodeType>) {
  return (
    <div
      role="button"
      aria-label={`${data.title} blueprint, ${data.entityCount} entities`}
      className="relative flex items-center gap-3 rounded-lg border px-4 py-3 hover:shadow-md focus-visible:ring-2 focus-visible:ring-ring"
      style={{
        width: 180,
        borderWidth: selected ? 2 : 1,
        borderColor: selected ? data.color.accent : data.color.border,
        backgroundColor: data.color.fill,
      }}
    >
      {/* Left accent bar */}
      <div
        className="absolute left-0 top-0 bottom-0 w-1 rounded-l-lg"
        style={{ backgroundColor: data.color.accent }}
      />

      {/* Icon */}
      <BlueprintIcon
        icon={data.icon}
        title={data.title}
        accentColor={data.color.accent}
      />

      {/* Content area */}
      <div className="flex min-w-0 flex-col gap-1">
        <div
          className="truncate text-sm font-semibold leading-tight"
          style={{ color: "var(--card-foreground)" }}
        >
          {data.title}
        </div>
        <Badge variant="secondary" className="text-xs">
          {data.entityCount} {data.entityCount === 1 ? "entity" : "entities"}
        </Badge>
      </div>

      {/* Connection handles */}
      <Handle
        type="target"
        position={Position.Top}
        className="!bg-border !h-2 !w-2"
      />
      <Handle
        type="source"
        position={Position.Bottom}
        className="!bg-border !h-2 !w-2"
      />
    </div>
  );
}
