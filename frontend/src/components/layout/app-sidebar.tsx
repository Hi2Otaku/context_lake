"use client";

import { GitFork, LayoutGrid, Search } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useBlueprints } from "@/lib/hooks/use-blueprints";

const navItems = [
  { title: "Catalog", href: "/catalog", icon: LayoutGrid },
  { title: "Data Model", href: "/data-model", icon: GitFork },
  { title: "Search", href: "/search", icon: Search },
];

export function AppSidebar() {
  const pathname = usePathname();
  const { data: blueprintsData } = useBlueprints();
  const blueprints = blueprintsData?.items ?? [];

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <SidebarMenu>
          {navItems.map((item) => {
            const isActive = pathname.startsWith(item.href);
            return (
              <SidebarMenuItem key={item.title}>
                <SidebarMenuButton
                  isActive={isActive}
                  tooltip={item.title}
                  render={<Link href={item.href} />}
                >
                  <item.icon className="h-4 w-4" />
                  <span>{item.title}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            );
          })}
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent>
        <ScrollArea className="flex-1">
          <SidebarGroup>
            <SidebarGroupLabel>Entity Types</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {blueprints.map((bp) => (
                  <SidebarMenuItem key={bp.identifier}>
                    <SidebarMenuButton
                      isActive={
                        pathname === "/catalog" &&
                        typeof window !== "undefined" &&
                        new URLSearchParams(window.location.search).get(
                          "type"
                        ) === bp.identifier
                      }
                      tooltip={bp.title}
                      render={
                        <Link href={`/catalog?type=${bp.identifier}`} />
                      }
                    >
                      <span>{bp.title}</span>
                    </SidebarMenuButton>
                    <SidebarMenuBadge>
                      {bp.icon ?? bp.identifier.charAt(0).toUpperCase()}
                    </SidebarMenuBadge>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </ScrollArea>
      </SidebarContent>

      <SidebarRail />
    </Sidebar>
  );
}
