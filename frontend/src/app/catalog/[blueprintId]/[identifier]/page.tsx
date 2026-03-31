"use client";

import { use } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useEntity } from "@/lib/hooks/use-entities";
import { getBlueprint } from "@/lib/api/blueprints";
import { EntityHeader } from "@/components/entity/entity-header";
import { PropertiesTab } from "@/components/entity/properties-tab";
import { RelationsTab } from "@/components/entity/relations-tab";
import { GraphTab } from "@/components/entity/graph-tab";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";

export default function EntityDetailPage({
  params,
}: {
  params: Promise<{ blueprintId: string; identifier: string }>;
}) {
  const { blueprintId, identifier } = use(params);

  const {
    data: entity,
    isLoading: entityLoading,
    isError: entityError,
  } = useEntity(blueprintId, identifier);

  const { data: blueprint, isLoading: blueprintLoading } = useQuery({
    queryKey: ["blueprint", blueprintId],
    queryFn: () => getBlueprint(blueprintId),
    enabled: !!blueprintId,
  });

  const isLoading = entityLoading || blueprintLoading;

  if (entityError) {
    return (
      <div className="space-y-6">
        <Breadcrumb>
          <BreadcrumbList>
            <BreadcrumbItem>
              <BreadcrumbLink render={<Link href="/catalog" />}>
                Catalog
              </BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              <BreadcrumbPage>{identifier}</BreadcrumbPage>
            </BreadcrumbItem>
          </BreadcrumbList>
        </Breadcrumb>

        <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-8 text-center">
          <h3 className="text-lg font-semibold">Entity not found</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            This entity may have been deleted or the URL is incorrect.{" "}
            <Link href="/catalog" className="underline underline-offset-2">
              Return to the catalog
            </Link>{" "}
            to browse available entities.
          </p>
        </div>
      </div>
    );
  }

  if (isLoading || !entity) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-5 w-64" />
        <Skeleton className="h-8 w-80" />
        <Skeleton className="h-5 w-48" />
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  const blueprintTitle = blueprint?.title ?? blueprintId;

  return (
    <div className="space-y-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href="/catalog" />}>
              Catalog
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href={`/catalog?type=${blueprintId}`} />}>
              {blueprintTitle}
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>{entity.title}</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <EntityHeader entity={entity} blueprintTitle={blueprintTitle} />

      <Tabs defaultValue="properties">
        <TabsList>
          <TabsTrigger value="properties">Properties</TabsTrigger>
          <TabsTrigger value="relations">Relations</TabsTrigger>
          <TabsTrigger value="graph">Graph</TabsTrigger>
        </TabsList>

        <TabsContent value="properties" className="mt-4">
          <PropertiesTab
            properties={entity.properties}
            schema={blueprint?.schema.properties ?? {}}
            entityId={entity.id}
          />
        </TabsContent>

        <TabsContent value="relations" className="mt-4">
          <RelationsTab
            entityId={entity.id}
            relations={blueprint?.relations ?? {}}
          />
        </TabsContent>

        <TabsContent value="graph" className="mt-4">
          <GraphTab
            entityId={entity.id}
            entityTitle={entity.title}
            entityBlueprintId={entity.blueprint_id}
            entityIdentifier={entity.identifier}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
