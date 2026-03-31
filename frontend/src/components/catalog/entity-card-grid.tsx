"use client";

import { useRouter } from "next/navigation";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { EntityResponse } from "@/lib/types/entity";

function formatRelativeTime(dateString: string): string {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHour = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHour / 24);

  if (diffDay > 30) {
    return date.toLocaleDateString();
  }
  if (diffDay > 0) {
    return `${diffDay} day${diffDay > 1 ? "s" : ""} ago`;
  }
  if (diffHour > 0) {
    return `${diffHour} hour${diffHour > 1 ? "s" : ""} ago`;
  }
  if (diffMin > 0) {
    return `${diffMin} minute${diffMin > 1 ? "s" : ""} ago`;
  }
  return "just now";
}

interface EntityCardGridProps {
  entities: EntityResponse[];
  isLoading?: boolean;
}

export function EntityCardGrid({ entities, isLoading }: EntityCardGridProps) {
  const router = useRouter();

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <Card key={i} className="min-h-[120px]">
            <CardHeader>
              <Skeleton className="h-5 w-32" />
            </CardHeader>
            <CardContent>
              <Skeleton className="mb-2 h-4 w-16" />
              <Skeleton className="mb-1 h-3 w-full" />
              <Skeleton className="mb-1 h-3 w-3/4" />
              <Skeleton className="h-3 w-1/2" />
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      {entities.map((entity) => {
        const propertyEntries = Object.entries(entity.properties).slice(0, 3);
        return (
          <Card
            key={entity.id}
            className="min-h-[120px] cursor-pointer transition-colors hover:border-primary hover:shadow-sm"
            onClick={() =>
              router.push(
                `/catalog/${entity.blueprint_id}/${entity.identifier}`
              )
            }
          >
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-2">
                <CardTitle className="text-sm font-semibold">
                  {entity.title}
                </CardTitle>
                <Badge variant="secondary" className="shrink-0 text-xs">
                  {entity.blueprint_id}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              {propertyEntries.length > 0 && (
                <div className="mb-2 space-y-1">
                  {propertyEntries.map(([key, value]) => (
                    <div key={key} className="flex gap-2 text-xs">
                      <span className="text-muted-foreground">{key}:</span>
                      <span className="truncate">
                        {typeof value === "object"
                          ? JSON.stringify(value)
                          : String(value ?? "")}
                      </span>
                    </div>
                  ))}
                </div>
              )}
              <p className="text-xs text-muted-foreground">
                Updated {formatRelativeTime(entity.updated_at)}
              </p>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
