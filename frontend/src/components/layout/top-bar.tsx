"use client";

import { useState } from "react";
import { Menu, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useSidebar } from "@/components/ui/sidebar";
import { ThemeToggle } from "./theme-toggle";
import { SearchCommand } from "@/components/search/search-command";

export function TopBar() {
  const { toggleSidebar } = useSidebar();
  const [searchOpen, setSearchOpen] = useState(false);

  return (
    <header className="flex h-12 items-center gap-4 border-b px-4">
      <Button variant="ghost" size="icon" onClick={toggleSidebar}>
        <Menu className="h-4 w-4" />
        <span className="sr-only">Toggle sidebar</span>
      </Button>

      <span className="text-sm font-semibold">Context Lake</span>

      <div className="flex-1">
        <button
          type="button"
          onClick={() => setSearchOpen(true)}
          className="flex h-8 w-full max-w-sm items-center gap-2 rounded-md border border-input bg-transparent px-3 text-sm text-muted-foreground ring-offset-background transition-colors hover:border-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <Search className="h-4 w-4" />
          <span>Search entities... (Cmd+K)</span>
        </button>
      </div>

      <SearchCommand
        externalOpen={searchOpen}
        onExternalOpenChange={setSearchOpen}
      />
      <ThemeToggle />
    </header>
  );
}
