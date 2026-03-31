"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Command,
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandList,
} from "@/components/ui/command";
import { useSemanticSearch, useSearchEntities } from "@/lib/hooks/use-search";
import { SearchResultItem } from "./search-results";
import type { EntityResponse } from "@/lib/types/entity";

function useDebounce<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}

interface SearchCommandProps {
  externalOpen?: boolean;
  onExternalOpenChange?: (open: boolean) => void;
}

export function SearchCommand({
  externalOpen,
  onExternalOpenChange,
}: SearchCommandProps = {}) {
  const router = useRouter();
  const [internalOpen, setInternalOpen] = useState(false);

  const open = externalOpen ?? internalOpen;
  const setOpen = onExternalOpenChange ?? setInternalOpen;
  const [query, setQuery] = useState("");
  const [searchMode, setSearchMode] = useState<"semantic" | "structured">(
    "semantic"
  );

  const debouncedQuery = useDebounce(query, 300);

  // Keyboard shortcut: Cmd+K / Ctrl+K
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setOpen(!open);
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, setOpen]);

  const {
    data: semanticResults,
    isLoading: semanticLoading,
    isError: semanticError,
  } = useSemanticSearch(
    searchMode === "semantic" ? debouncedQuery : "",
    { limit: 10 }
  );

  const {
    data: structuredResults,
    isLoading: structuredLoading,
    isError: structuredError,
  } = useSearchEntities({
    query: searchMode === "structured" ? debouncedQuery : undefined,
    limit: 10,
  });

  const isLoading =
    searchMode === "semantic" ? semanticLoading : structuredLoading;
  const isError =
    searchMode === "semantic" ? semanticError : structuredError;

  const handleSelect = useCallback(
    (entity: EntityResponse) => {
      setOpen(false);
      setQuery("");
      router.push(`/catalog/${entity.blueprint_id}/${entity.identifier}`);
    },
    [router, setOpen]
  );

  const semanticItems = semanticResults?.items ?? [];
  const structuredItems = structuredResults?.pages?.[0]?.items ?? [];

  const hasQuery = debouncedQuery.length > 0;

  return (
    <CommandDialog
      open={open}
      onOpenChange={setOpen}
      title="Search entities"
      description="Search for entities across the catalog"
    >
      <Command shouldFilter={false}>
        <CommandInput
          placeholder="Search entities..."
          value={query}
          onValueChange={setQuery}
        />

        <div className="flex items-center gap-1 border-b px-3 py-1.5">
          <button
            type="button"
            onClick={() => setSearchMode("semantic")}
            className={`rounded-md px-2 py-0.5 text-xs font-medium transition-colors ${
              searchMode === "semantic"
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Semantic
          </button>
          <button
            type="button"
            onClick={() => setSearchMode("structured")}
            className={`rounded-md px-2 py-0.5 text-xs font-medium transition-colors ${
              searchMode === "structured"
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Structured
          </button>
        </div>

        <CommandList>
          {isError && hasQuery && (
            <div className="py-6 text-center text-sm">
              <p className="font-medium">Search unavailable</p>
              <p className="text-muted-foreground">
                The search service could not process your query. Try again in a
                moment.
              </p>
            </div>
          )}

          {isLoading && hasQuery && (
            <div className="py-6 text-center text-sm text-muted-foreground">
              Searching...
            </div>
          )}

          {!isLoading && !isError && hasQuery && (
            <>
              {searchMode === "semantic" && semanticItems.length === 0 && (
                <CommandEmpty>
                  <p className="font-medium">No results</p>
                  <p className="text-muted-foreground">
                    No entities match your search. Try different keywords or
                    check your spelling.
                  </p>
                </CommandEmpty>
              )}

              {searchMode === "structured" &&
                structuredItems.length === 0 && (
                  <CommandEmpty>
                    <p className="font-medium">No results</p>
                    <p className="text-muted-foreground">
                      No entities match your search. Try different keywords or
                      check your spelling.
                    </p>
                  </CommandEmpty>
                )}

              {searchMode === "semantic" && semanticItems.length > 0 && (
                <CommandGroup heading="Results">
                  {semanticItems.map((item) => (
                    <SearchResultItem
                      key={item.entity.id}
                      entity={item.entity}
                      score={item.score}
                      onSelect={handleSelect}
                    />
                  ))}
                </CommandGroup>
              )}

              {searchMode === "structured" && structuredItems.length > 0 && (
                <CommandGroup heading="Results">
                  {structuredItems.map((entity) => (
                    <SearchResultItem
                      key={entity.id}
                      entity={entity}
                      onSelect={handleSelect}
                    />
                  ))}
                </CommandGroup>
              )}
            </>
          )}

          {!hasQuery && (
            <div className="py-6 text-center text-sm text-muted-foreground">
              Type to search entities...
            </div>
          )}
        </CommandList>
      </Command>
    </CommandDialog>
  );
}
