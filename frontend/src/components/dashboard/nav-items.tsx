"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FolderKanban, Home, MessageSquare, Settings } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

export type NavItem = {
  href: string;
  label: string;
  icon: "chat" | "home" | "projects" | "settings";
};

const ICONS = {
  chat: MessageSquare,
  home: Home,
  projects: FolderKanban,
  settings: Settings,
};

export function NavItems({
  items,
  collapsed,
}: {
  items: NavItem[];
  collapsed?: boolean;
}) {
  const pathname = usePathname();

  return (
    <nav className="space-y-0.5">
      {items.map((item) => {
        const Icon = ICONS[item.icon];
        // Exact-match for top-level pages (Home, Settings) so sub-routes like
        // /dashboard/settings/* never light up multiple items at once.
        const exactOnly = item.href === "/dashboard" || item.href === "/dashboard/settings";
        const active =
          pathname === item.href ||
          (!exactOnly && pathname.startsWith(item.href));
        const button = (
          <Link
            href={item.href}
            className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
              active
                ? "bg-emerald-50 text-emerald-700"
                : "text-slate-700 hover:bg-slate-100"
            } ${collapsed ? "justify-center" : ""}`}
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!collapsed && <span className="truncate">{item.label}</span>}
          </Link>
        );
        if (!collapsed) return <div key={item.href}>{button}</div>;
        return (
          <Tooltip key={item.href}>
            <TooltipTrigger render={button} />
            <TooltipContent side="right">{item.label}</TooltipContent>
          </Tooltip>
        );
      })}
    </nav>
  );
}
