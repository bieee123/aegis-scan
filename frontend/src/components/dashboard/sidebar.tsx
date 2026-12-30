"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense } from "react";
import { LogOut, PanelLeftClose, PanelLeftOpen, Plus, ShieldCheck, User } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { NavItems, type NavItem } from "@/components/dashboard/nav-items";
import { RecentScansList } from "@/components/dashboard/recent-scans-list";
import { clearAuth } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useIsAuthed, useStoredUser } from "@/lib/use-auth";

const NAV_AUTHED: NavItem[] = [
  { href: "/chat", label: "nav.chat", icon: "chat" },
  { href: "/dashboard", label: "nav.home", icon: "home" },
  { href: "/dashboard/projects", label: "nav.projects", icon: "projects" },
  { href: "/dashboard/settings", label: "nav.settings", icon: "settings" },
  { href: "/dashboard/settings/ai", label: "nav.ai", icon: "ai" },
  {
    href: "/dashboard/settings/security",
    label: "nav.security",
    icon: "security",
  },
];

const NAV_GUEST: NavItem[] = [{ href: "/chat", label: "nav.chat", icon: "chat" }];

function avatarInitial(user: { name?: string | null; email?: string | null } | null): string {
  const source = user?.name || user?.email || "A";
  return source.slice(0, 1).toUpperCase();
}

export function Sidebar({
  collapsed,
  onToggle,
}: {
  collapsed: boolean;
  onToggle: () => void;
}) {
  const router = useRouter();
  const authed = useIsAuthed();
  const user = useStoredUser();
  const { t } = useI18n();
  const nav = authed ? NAV_AUTHED : NAV_GUEST;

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

  const profileButton = (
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
              href="/dashboard"
              className="flex items-center gap-2 font-bold text-sidebar-foreground"
            >
              <ShieldCheck className="h-6 w-6 text-emerald-500" />
              AegisScan
            </Link>
            {toggle}
          </>
        )}
      </div>

      <div className="shrink-0 px-2 pt-3">
        <Button
          variant="default"
          size="sm"
          className="w-full"
          render={<Link href="/chat" />}
        >
          <span className={collapsed ? "mx-auto" : ""}>
            <Plus className="h-4 w-4" />
          </span>
          {!collapsed && <span className="ml-1">{t("sidebar.newScan")}</span>}
        </Button>
      </div>

      <div className="mt-3 shrink-0 px-2">
        <Suspense fallback={null}>
          <NavItems items={nav} collapsed={collapsed} />
        </Suspense>
      </div>

      {user?.role === "SUPER_ADMIN" && (
        <div className="mt-3 shrink-0 px-2">
          <Tooltip>
            <TooltipTrigger
              render={
                <Link
                  href="/admin"
                  className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium text-foreground transition-colors hover:bg-accent ${
                    collapsed ? "justify-center" : ""
                  }`}
                >
                  <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-500" />
                  {!collapsed && <span className="truncate">Admin</span>}
                </Link>
              }
            />
            <TooltipContent side="right">Admin dashboard</TooltipContent>
          </Tooltip>
        </div>
      )}

      {authed && (
        <div className="mt-3 min-h-0 flex-1 overflow-y-auto border-t border-border p-2">
          <div className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
            {collapsed ? "" : t("sidebar.recentScans")}
          </div>
          <RecentScansList iconOnly={collapsed} />
        </div>
      )}

      <div className="shrink-0 border-t border-border p-2">
        {authed && user ? (
          collapsed ? (
            <div className="flex justify-center">
              <Tooltip>
                <TooltipTrigger render={profileButton} />
                <TooltipContent side="right">
                  {t("nav.profile")}
                </TooltipContent>
              </Tooltip>
            </div>
          ) : (
            <div className="flex items-center gap-2 rounded-lg px-2 py-2">
              <Button
                variant="ghost"
                size="icon"
                render={<Link href="/dashboard/profile" />}
                aria-label={t("nav.profile")}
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
                      aria-label={t("sidebar.signOut")}
                    >
                      <LogOut className="h-4 w-4" />
                    </Button>
                  }
                />
                <TooltipContent>{t("sidebar.signOut")}</TooltipContent>
              </Tooltip>
            </div>
          )
        ) : collapsed ? (
          <div className="flex justify-center">
            <Tooltip>
              <TooltipTrigger
                render={
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => router.push("/login")}
                    aria-label={t("sidebar.signIn")}
                  >
                    <User className="h-5 w-5" />
                  </Button>
                }
              />
              <TooltipContent side="right">
                {t("sidebar.signIn")}
              </TooltipContent>
            </Tooltip>
          </div>
        ) : (
          <Button
            variant="outline"
            size="sm"
            className="w-full"
            onClick={() => router.push("/login")}
          >
            {t("sidebar.signIn")}
          </Button>
        )}
      </div>
    </aside>
  );
}
