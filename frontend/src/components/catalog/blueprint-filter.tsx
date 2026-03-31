"use client";

import { useBlueprints } from "@/lib/hooks/use-blueprints";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface BlueprintFilterProps {
  selectedBlueprint: string | null;
  onBlueprintChange: (blueprint: string | null) => void;
}

export function BlueprintFilter({
  selectedBlueprint,
  onBlueprintChange,
}: BlueprintFilterProps) {
  const { data: blueprintsData } = useBlueprints();
  const blueprints = blueprintsData?.items ?? [];

  return (
    <div className="flex flex-col gap-1">
      <Button
        variant="ghost"
        size="sm"
        className={cn(
          "justify-start",
          selectedBlueprint === null &&
            "border-l-2 border-primary bg-muted"
        )}
        onClick={() => onBlueprintChange(null)}
      >
        All Types
      </Button>
      {blueprints.map((bp) => (
        <Button
          key={bp.identifier}
          variant="ghost"
          size="sm"
          className={cn(
            "justify-between",
            selectedBlueprint === bp.identifier &&
              "border-l-2 border-primary bg-muted"
          )}
          onClick={() =>
            onBlueprintChange(
              selectedBlueprint === bp.identifier ? null : bp.identifier
            )
          }
        >
          <span>{bp.title}</span>
          <Badge variant="secondary" className="ml-2 text-xs">
            {bp.identifier.charAt(0).toUpperCase()}
          </Badge>
        </Button>
      ))}
    </div>
  );
}
