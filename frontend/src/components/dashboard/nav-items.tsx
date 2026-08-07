"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import {
  BrainCircuit,
  FolderKanban,
  Home,
  MessageSquare,
  Settings,
  ShieldAlert,
} from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

export type NavItem = {
  href: string;
  label: string;
  icon: "chat" | "home" | "projects" | "settings" | "ai" | "security";
};

const ICONS = {
  chat: MessageSquare,
  home: Home,
  projects: FolderKanban,
  settings: Settings,
  ai: BrainCircuit,
  security: ShieldAlert,
};

function isActive(
  item: NavItem,
  pathname: string,
  searchParams: URLSearchParams,
): boolean {
  const [hrefPath, hrefQuery = ""] = item.href.split("?");
  const isPrefix =
    hrefPath !== "/dashboard" &&
    hrefPath !== "/dashboard/settings" &&
    pathname.startsWith(hrefPath);
  if (pathname !== hrefPath && !isPrefix) return false;

  // Settings lives as one page with tabs; only the matching tab lights up so
  // sub-routes never highlight multiple items at once.
  if (hrefPath === "/dashboard/settings") {
    const tab = searchParams.get("tab");
    const want = new URLSearchParams(hrefQuery).get("tab");
    if (want == null) return tab == null || tab === "account";
    return tab === want;
  }
  if (!hrefQuery) return true;

  const q = new URLSearchParams(hrefQuery);
  for (const [k, v] of q) {
    if (searchParams.get(k) !== v) return false;
  }
  return true;
}

export function NavItems({
  items,
  collapsed,
}: {
  items: NavItem[];
  collapsed?: boolean;
}) {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  return (
    <nav className="space-y-0.5">
      {items.map((item) => {
        const Icon = ICONS[item.icon];
        const active = isActive(item, pathname, searchParams);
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
