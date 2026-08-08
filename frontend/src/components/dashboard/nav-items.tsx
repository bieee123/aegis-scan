"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BrainCircuit,
  FolderKanban,
  Home,
  MessageSquare,
  Settings,
  ShieldAlert,
} from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useI18n, type I18nKey } from "@/lib/i18n";

export type NavItem = {
  href: string;
  label: I18nKey;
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

function isActive(item: NavItem, pathname: string): boolean {
  const hrefPath = item.href.split("?")[0];
  const isPrefix =
    hrefPath !== "/dashboard" &&
    hrefPath !== "/dashboard/settings" &&
    pathname.startsWith(hrefPath);
  return pathname === hrefPath || isPrefix;
}

export function NavItems({
  items,
  collapsed,
}: {
  items: NavItem[];
  collapsed?: boolean;
}) {
  const pathname = usePathname();
  const { t } = useI18n();

  return (
    <nav className="space-y-0.5">
      {items.map((item) => {
        const Icon = ICONS[item.icon];
        const active = isActive(item, pathname);
        const button = (
          <Link
            href={item.href}
            className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
              active
                ? "bg-emerald-500/150/15 text-emerald-500"
                : "text-foreground hover:bg-accent"
            } ${collapsed ? "justify-center" : ""}`}
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!collapsed && <span className="truncate">{t(item.label)}</span>}
          </Link>
        );
        if (!collapsed) return <div key={item.href}>{button}</div>;
        return (
          <Tooltip key={item.href}>
            <TooltipTrigger render={button} />
            <TooltipContent side="right">{t(item.label)}</TooltipContent>
          </Tooltip>
        );
      })}
    </nav>
  );
}
