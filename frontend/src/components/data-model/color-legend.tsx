"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";
import { getBlueprintColor } from "@/lib/utils/palette";

interface ColorLegendProps {
  items: Array<{ identifier: string; title: string }>;
  isDark: boolean;
}

export function ColorLegend({ items, isDark }: ColorLegendProps) {
  const [isExpanded, setIsExpanded] = useState(true);

  if (items.length === 0) return null;

  return (
    <div className="absolute top-4 right-4 z-10 max-w-[200px]">
      <div className="bg-card border rounded-lg shadow-sm p-4">
        <div className="flex justify-between items-center">
          <span className="text-xs font-semibold leading-[1.2]">Legend</span>
          <button
            type="button"
            onClick={() => setIsExpanded((v) => !v)}
            aria-expanded={isExpanded}
            aria-label={isExpanded ? "Hide color legend" : "Show color legend"}
            className="text-muted-foreground hover:text-foreground"
          >
            <ChevronDown
              size={16}
              className={`motion-safe:transition-transform motion-safe:duration-200 ${
                !isExpanded ? "rotate-180" : ""
              }`}
            />
          </button>
        </div>
        <div
          className={`motion-safe:transition-all motion-safe:duration-200 ${
            isExpanded
              ? "max-h-[200px] overflow-y-auto mt-2"
              : "max-h-0 overflow-hidden"
          }`}
        >
          <ul className="space-y-1">
            {items.map((item) => (
              <li key={item.identifier} className="flex items-center gap-2">
                <span
                  aria-hidden="true"
                  className="size-2.5 shrink-0 rounded-full"
                  style={{
                    backgroundColor: getBlueprintColor(item.identifier, isDark)
                      .accent,
                  }}
                />
                <span className="text-xs text-card-foreground truncate">
                  {item.title}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
