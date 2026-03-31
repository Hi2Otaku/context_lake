"use client";

import { LayoutGrid, LayoutList } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface ViewToggleProps {
  viewMode: "table" | "card";
  onViewModeChange: (mode: "table" | "card") => void;
}

export function ViewToggle({ viewMode, onViewModeChange }: ViewToggleProps) {
  return (
    <div className="flex items-center gap-1 rounded-md border p-1">
      <Button
        variant="ghost"
        size="icon"
        className={cn(
          "h-7 w-7",
          viewMode === "table" && "bg-muted"
        )}
        onClick={() => onViewModeChange("table")}
      >
        <LayoutList className="h-4 w-4" />
        <span className="sr-only">Table view</span>
      </Button>
      <Button
        variant="ghost"
        size="icon"
        className={cn(
          "h-7 w-7",
          viewMode === "card" && "bg-muted"
        )}
        onClick={() => onViewModeChange("card")}
      >
        <LayoutGrid className="h-4 w-4" />
        <span className="sr-only">Card view</span>
      </Button>
    </div>
  );
}
