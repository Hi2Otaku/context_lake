"use client";

import { useCallback, useMemo, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useSearchEntities } from "@/lib/hooks/use-search";
import { EntityTable } from "@/components/catalog/entity-table";
import { EntityCardGrid } from "@/components/catalog/entity-card-grid";
import { ViewToggle } from "@/components/catalog/view-toggle";
import { BlueprintFilter } from "@/components/catalog/blueprint-filter";
import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";

const PAGE_SIZE = 25;

export default function CatalogPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const selectedBlueprint = searchParams.get("type");

  const [viewMode, setViewMode] = useState<"table" | "card">("table");
  const [pageIndex, setPageIndex] = useState(0);
  const [cursors, setCursors] = useState<(string | undefined)[]>([undefined]);

  const searchRequest = useMemo(
    () => ({
      blueprint: selectedBlueprint ?? undefined,
      limit: PAGE_SIZE,
      cursor: cursors[pageIndex],
    }),
    [selectedBlueprint, pageIndex, cursors]
  );

  const { data, isLoading, isError } = useSearchEntities(searchRequest);

  const currentPage = data?.pages?.[0];
  const entities = currentPage?.items ?? [];
  const hasMore = currentPage?.has_more ?? false;

  const handleBlueprintChange = useCallback(
    (blueprint: string | null) => {
      setPageIndex(0);
      setCursors([undefined]);
      if (blueprint) {
        router.push(`/catalog?type=${blueprint}`);
      } else {
        router.push("/catalog");
      }
    },
    [router]
  );

  const handleNextPage = useCallback(() => {
    if (hasMore && currentPage?.next_cursor) {
      const nextIdx = pageIndex + 1;
      setCursors((prev) => {
        const updated = [...prev];
        updated[nextIdx] = currentPage.next_cursor ?? undefined;
        return updated;
      });
      setPageIndex(nextIdx);
    }
  }, [hasMore, currentPage, pageIndex]);

  const handlePrevPage = useCallback(() => {
    if (pageIndex > 0) {
      setPageIndex((prev) => prev - 1);
    }
  }, [pageIndex]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-[28px] font-semibold leading-[1.2]">Catalog</h1>
        <ViewToggle viewMode={viewMode} onViewModeChange={setViewMode} />
      </div>

      <div className="flex gap-6">
        <aside className="hidden w-48 shrink-0 md:block">
          <h2 className="mb-3 text-xs font-medium text-muted-foreground">
            Filter by Type
          </h2>
          <BlueprintFilter
            selectedBlueprint={selectedBlueprint}
            onBlueprintChange={handleBlueprintChange}
          />
        </aside>

        <div className="min-w-0 flex-1 space-y-4">
          {isError ? (
            <div className="rounded-lg border border-destructive/20 bg-destructive/5 p-8 text-center">
              <h3 className="text-lg font-semibold">Something went wrong</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                Unable to load data from the catalog. Check that the backend is
                running and try refreshing.
              </p>
            </div>
          ) : entities.length === 0 && !isLoading ? (
            <div className="rounded-lg border p-8 text-center">
              <h3 className="text-lg font-semibold">No entities found</h3>
              <p className="mt-1 text-sm text-muted-foreground">
                No entities match your current filters. Try removing filters or
                syncing data from an integration.
              </p>
            </div>
          ) : viewMode === "table" ? (
            <EntityTable entities={entities} isLoading={isLoading} />
          ) : (
            <EntityCardGrid entities={entities} isLoading={isLoading} />
          )}

          {(hasMore || pageIndex > 0) && !isLoading && entities.length > 0 && (
            <Pagination>
              <PaginationContent>
                <PaginationItem>
                  <PaginationPrevious
                    onClick={handlePrevPage}
                    className={
                      pageIndex === 0
                        ? "pointer-events-none opacity-50"
                        : "cursor-pointer"
                    }
                  />
                </PaginationItem>
                <PaginationItem>
                  <span className="px-3 text-sm text-muted-foreground">
                    Page {pageIndex + 1}
                  </span>
                </PaginationItem>
                <PaginationItem>
                  <PaginationNext
                    onClick={handleNextPage}
                    className={
                      !hasMore
                        ? "pointer-events-none opacity-50"
                        : "cursor-pointer"
                    }
                  />
                </PaginationItem>
              </PaginationContent>
            </Pagination>
          )}
        </div>
      </div>
    </div>
  );
}
