"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowLeft,
  BrainCircuit,
  CalendarClock,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  ScanLine,
  ScrollText,
  Server,
  ShieldAlert,
  ShieldCheck,
  Users,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { clearAuth } from "@/lib/api";
import { useStoredUser } from "@/lib/use-auth";

const NAV_ITEMS = [
  { href: "/admin", label: "Overview", icon: LayoutDashboard },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/projects", label: "Projects", icon: FolderKanban },
  { href: "/admin/scans", label: "Scans", icon: ScanLine },
  { href: "/admin/ai-providers", label: "AI Providers", icon: BrainCircuit },
  { href: "/admin/schedules", label: "Schedules", icon: CalendarClock },
  { href: "/admin/security", label: "Security", icon: ShieldAlert },
  { href: "/admin/system", label: "System", icon: Server },
  { href: "/admin/audit-log", label: "Audit Log", icon: ScrollText },
];

function avatarInitial(user: { name?: string | null; email?: string | null } | null): string {
  const source = user?.name || user?.email || "A";
  return source.slice(0, 1).toUpperCase();
}

export function AdminSidebar({
  collapsed,
  onToggle,
}: {
  collapsed: boolean;
  onToggle: () => void;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const user = useStoredUser();

  const logout = () => {
    clearAuth();
    router.replace("/");
    router.refresh();
  };

  const toggle = (
    <Button
      variant="ghost"
      size="icon"
      onClick={onToggle}
      aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
    >
      {collapsed ? (
        <PanelLeftOpen className="h-5 w-5" />
      ) : (
        <PanelLeftClose className="h-5 w-5" />
      )}
    </Button>
  );

  const profileLink = (
    <Button
      variant="ghost"
      size="icon"
      render={<Link href="/dashboard/profile" />}
      aria-label="Profile"
    >
      <span className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-600 text-sm font-bold text-white">
        {avatarInitial(user)}
      </span>
    </Button>
  );

  const backToDashboard = (
    <Link
      href="/dashboard"
      className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium text-foreground transition-colors hover:bg-accent ${
        collapsed ? "justify-center" : ""
      }`}
    >
      <ArrowLeft className="h-4 w-4 shrink-0" />
      {!collapsed && <span className="truncate">Back to dashboard</span>}
    </Link>
  );

  return (
    <aside
      className={`flex shrink-0 flex-col border-r border-border bg-sidebar transition-all duration-200 ${
        collapsed ? "w-16" : "w-64"
      }`}
    >
      <div
        className={`flex h-14 shrink-0 items-center border-b border-border ${
          collapsed ? "justify-center px-2" : "justify-between px-3"
        }`}
      >
        {collapsed ? (
          toggle
        ) : (
          <>
            <Link
              href="/admin"
              className="flex items-center gap-2 font-bold text-sidebar-foreground"
            >
              <ShieldCheck className="h-6 w-6 text-emerald-500" />
              AegisScan Admin
            </Link>
            {toggle}
          </>
        )}
      </div>

      <div className="mt-3 min-h-0 flex-1 overflow-y-auto px-2">
        <div className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
          {collapsed ? "" : "Super Admin"}
        </div>
        <nav className="space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/admin"
                ? pathname === "/admin"
                : pathname.startsWith(item.href);
            const link = (
              <Link
                href={item.href}
                className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-emerald-500/15 text-emerald-500"
                    : "text-foreground hover:bg-accent"
                } ${collapsed ? "justify-center" : ""}`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
            if (!collapsed) return <div key={item.href}>{link}</div>;
            return (
              <Tooltip key={item.href}>
                <TooltipTrigger render={link} />
                <TooltipContent side="right">{item.label}</TooltipContent>
              </Tooltip>
            );
          })}
        </nav>
      </div>

      <div className="shrink-0 border-t border-border p-2">
        {collapsed ? (
          <div className="flex justify-center">
            <Tooltip>
              <TooltipTrigger render={backToDashboard} />
              <TooltipContent side="right">Back to dashboard</TooltipContent>
            </Tooltip>
          </div>
        ) : (
          backToDashboard
        )}
      </div>

      {user && (
        <div className="shrink-0 border-t border-border p-2">
          {collapsed ? (
            <div className="flex justify-center">
              <Tooltip>
                <TooltipTrigger render={profileLink} />
                <TooltipContent side="right">Profile</TooltipContent>
              </Tooltip>
            </div>
          ) : (
            <div className="flex items-center gap-2 rounded-lg px-2 py-2">
              <Button
                variant="ghost"
                size="icon"
                render={<Link href="/dashboard/profile" />}
                aria-label="Profile"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-sm font-bold text-white">
                  {avatarInitial(user)}
                </span>
              </Button>
              <Link
                href="/dashboard/profile"
                className="min-w-0 flex-1 rounded-md px-1 py-1 hover:bg-accent"
              >
                <p className="truncate text-sm font-medium text-sidebar-foreground">
                  {user.name || "AegisScan user"}
                </p>
                <p className="truncate text-xs text-muted-foreground">{user.email}</p>
              </Link>
              <Tooltip>
                <TooltipTrigger
                  render={
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={logout}
                      aria-label="Sign out"
                    >
                      <LogOut className="h-4 w-4" />
                    </Button>
                  }
                />
                <TooltipContent>Sign out</TooltipContent>
              </Tooltip>
            </div>
          )}
        </div>
      )}
    </aside>
  );
}
