"use client";

import { useDataModelGraph } from "@/lib/hooks/use-data-model-graph";
import { Skeleton } from "@/components/ui/skeleton";
import { GitFork } from "lucide-react";

export default function DataModelPage() {
  const { data, isLoading, isError } = useDataModelGraph();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <h1 className="text-[28px] font-semibold leading-[1.2]">Data Model</h1>
        <div className="flex items-center justify-center rounded-lg border p-12">
          <div className="space-y-3 w-full max-w-md">
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-8 w-3/4" />
            <Skeleton className="h-8 w-1/2" />
          </div>
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="space-y-6">
        <h1 className="text-[28px] font-semibold leading-[1.2]">Data Model</h1>
        <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-8 text-center">
          <h3 className="text-lg font-semibold">Something went wrong</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Unable to load the data model graph. Check that the backend is
            running and try refreshing.
          </p>
        </div>
      </div>
    );
  }

  const isEmpty = !data || data.nodes.length === 0;

  if (isEmpty) {
    return (
      <div className="space-y-6">
        <h1 className="text-[28px] font-semibold leading-[1.2]">Data Model</h1>
        <div className="rounded-lg border p-8 text-center">
          <GitFork className="mx-auto h-10 w-10 text-muted-foreground" />
          <h3 className="mt-3 text-lg font-semibold">No blueprints yet</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Create blueprints to see the data model graph showing entity types
            and their relationships.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-[28px] font-semibold leading-[1.2]">Data Model</h1>
      <div className="rounded-lg border p-8 text-center text-sm text-muted-foreground">
        Graph canvas placeholder -- {data.nodes.length} blueprints,{" "}
        {data.edges.length} relations. React Flow rendering will be added in
        Phase 13.
      </div>
    </div>
  );
}
