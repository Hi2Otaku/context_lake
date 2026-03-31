"use client";

import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useSidebar } from "@/components/ui/sidebar";
import { ThemeToggle } from "./theme-toggle";

export function TopBar() {
  const { toggleSidebar } = useSidebar();

  return (
    <header className="flex h-12 items-center gap-4 border-b px-4">
      <Button variant="ghost" size="icon" onClick={toggleSidebar}>
        <Menu className="h-4 w-4" />
        <span className="sr-only">Toggle sidebar</span>
      </Button>

      <span className="text-sm font-semibold">Context Lake</span>

      <div className="flex-1">
        <Input
          placeholder="Search entities... (Cmd+K)"
          className="max-w-sm"
          readOnly
        />
      </div>

      <ThemeToggle />
    </header>
  );
}
