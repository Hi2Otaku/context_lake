"use client";

import { Badge } from "@/components/ui/badge";
import { CommandItem } from "@/components/ui/command";
import type { EntityResponse } from "@/lib/types/entity";

interface SearchResultItemProps {
  entity: EntityResponse;
  score?: number;
  onSelect: (entity: EntityResponse) => void;
}

export function SearchResultItem({
  entity,
  score,
  onSelect,
}: SearchResultItemProps) {
  return (
    <CommandItem
      value={`${entity.title}-${entity.identifier}`}
      onSelect={() => onSelect(entity)}
    >
      <div className="flex flex-1 items-center gap-2">
        <span className="font-medium">{entity.title}</span>
        <Badge variant="secondary">{entity.blueprint_id}</Badge>
      </div>
      {score !== undefined && (
        <span className="ml-auto text-xs text-muted-foreground">
          {(score * 100).toFixed(0)}% match
        </span>
      )}
    </CommandItem>
  );
}
