"use client";

import { useQuery } from "@tanstack/react-query";
import { icons, X } from "lucide-react";
import Link from "next/link";

import { getBlueprint } from "@/lib/api/blueprints";
import type { BlueprintResponse } from "@/lib/types/blueprint";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";

interface BlueprintDetailPanelProps {
  identifier: string;
  entityCount: number;
  onClose: () => void;
}

/** Renders a blueprint icon with emoji, Lucide icon, or first-letter fallback. */
function BlueprintIcon({
  icon,
  title,
}: {
  icon: string | null;
  title: string;
}) {
  if (icon && /^\p{Emoji}/u.test(icon)) {
    return <span className="text-2xl">{icon}</span>;
  }

  if (icon) {
    const pascalName = icon
      .split("-")
      .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
      .join("") as keyof typeof icons;
    const LucideIcon = icons[pascalName];
    if (LucideIcon) {
      return (
        <LucideIcon
          className="h-7 w-7"
          style={{ color: "var(--primary)" }}
        />
      );
    }
  }

  return (
    <div
      className="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold text-white"
      style={{ backgroundColor: "var(--primary)" }}
    >
      {title.charAt(0).toUpperCase()}
    </div>
  );
}

export function BlueprintDetailPanel({
  identifier,
  entityCount,
  onClose,
}: BlueprintDetailPanelProps) {
  const { data: blueprint, isLoading } = useQuery({
    queryKey: ["blueprint", identifier],
    queryFn: () => getBlueprint(identifier),
    enabled: !!identifier,
  });

  const ctaText =
    entityCount === 0
      ? "View in catalog"
      : `View ${entityCount} ${entityCount === 1 ? "entity" : "entities"}`;

  return (
    <div
      className="flex flex-col h-full"
      role="complementary"
      aria-label="Blueprint details"
    >
      {/* Header */}
      <div className="flex items-center justify-between p-6 border-b border-border">
        <div className="flex items-center gap-3 min-w-0">
          <BlueprintIcon
            icon={blueprint?.icon ?? null}
            title={blueprint?.title ?? identifier}
          />
          <h2
            className="text-lg font-semibold truncate"
            style={{ color: "var(--card-foreground)" }}
          >
            {blueprint?.title ?? identifier}
          </h2>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={onClose}
          aria-label="Close panel"
          className="flex-shrink-0"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Scrollable body */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {isLoading ? (
          <LoadingSkeleton />
        ) : blueprint ? (
          <LoadedContent
            blueprint={blueprint}
            identifier={identifier}
            entityCount={entityCount}
            ctaText={ctaText}
          />
        ) : null}
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <>
      {/* Description skeleton */}
      <Skeleton className="h-4 w-4/5" />

      <Separator />

      {/* Entity count skeleton */}
      <div className="space-y-3">
        <Skeleton className="h-4 w-1/3" />
        <Skeleton className="h-10 w-full" />
      </div>

      <Separator />

      {/* Properties skeleton */}
      <div className="space-y-2">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-4 w-3/5" />
        <Skeleton className="h-4 w-2/5" />
        <Skeleton className="h-4 w-3/5" />
      </div>

      <Separator />

      {/* Relations skeleton */}
      <div className="space-y-2">
        <Skeleton className="h-4 w-20" />
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-3/4" />
      </div>
    </>
  );
}

function LoadedContent({
  blueprint,
  identifier,
  entityCount,
  ctaText,
}: {
  blueprint: BlueprintResponse;
  identifier: string;
  entityCount: number;
  ctaText: string;
}) {
  const properties = Object.entries(blueprint.schema.properties);
  const relations = Object.entries(blueprint.relations);

  return (
    <>
      {/* Description */}
      {blueprint.description && (
        <>
          <p className="text-sm text-muted-foreground">
            {blueprint.description}
          </p>
          <Separator />
        </>
      )}

      {/* Entity count + CTA */}
      <div className="space-y-3">
        <p className="text-sm text-muted-foreground">
          {entityCount} {entityCount === 1 ? "entity" : "entities"}
        </p>
        <Link
          href={`/catalog?type=${identifier}`}
          className="inline-flex w-full items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-sm hover:bg-primary/90 transition-colors"
        >
          {ctaText}
        </Link>
      </div>

      <Separator />

      {/* Properties table */}
      <div>
        <h3 className="text-sm font-semibold mb-2">Properties</h3>
        {properties.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No properties defined
          </p>
        ) : (
          <div className="rounded-md border">
            {properties.map(([key, prop]) => (
              <div
                key={key}
                className="flex items-center justify-between px-3 py-2 border-b last:border-b-0"
              >
                <span className="text-sm font-mono">{key}</span>
                <Badge variant="secondary" className="text-xs">
                  {prop.type}
                  {prop.format ? ` (${prop.format})` : ""}
                </Badge>
              </div>
            ))}
          </div>
        )}
      </div>

      <Separator />

      {/* Relations list */}
      <div>
        <h3 className="text-sm font-semibold mb-2">Relations</h3>
        {relations.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No relations defined
          </p>
        ) : (
          <div className="space-y-2">
            {relations.map(([key, rel], idx) => (
              <div
                key={`${key}-${idx}`}
                className="flex items-center justify-between px-3 py-2 rounded-md border"
              >
                <span className="text-sm">
                  {rel.title}{" "}
                  <span className="text-muted-foreground">&rarr;</span>{" "}
                  <span className="font-mono text-xs">{rel.target}</span>
                </span>
                <Badge variant="secondary" className="text-xs">
                  {rel.many ? "many" : "single"}
                </Badge>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
