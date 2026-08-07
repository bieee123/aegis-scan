"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense } from "react";
import { ChevronsLeft, LogOut, Plus, ShieldCheck, User } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { NavItems, type NavItem } from "@/components/dashboard/nav-items";
import { RecentScansList } from "@/components/dashboard/recent-scans-list";
import { clearAuth } from "@/lib/api";
import { useIsAuthed, useStoredUser } from "@/lib/use-auth";

const NAV_AUTHED: NavItem[] = [
  { href: "/chat", label: "Chat", icon: "chat" },
  { href: "/dashboard", label: "Home", icon: "home" },
  { href: "/dashboard/projects", label: "Projects", icon: "projects" },
  { href: "/dashboard/settings", label: "Settings", icon: "settings" },
  { href: "/dashboard/settings?tab=ai", label: "AI Settings", icon: "ai" },
  {
    href: "/dashboard/settings?tab=security",
    label: "Security",
    icon: "security",
  },
];

const NAV_GUEST: NavItem[] = [{ href: "/chat", label: "Chat", icon: "chat" }];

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
      <ChevronsLeft
        className={`h-5 w-5 transition-transform duration-200 ${
          collapsed ? "rotate-180" : ""
        }`}
      />
    </Button>
  );

  return (
    <aside
      className={`flex shrink-0 flex-col border-r border-slate-200 bg-white transition-all duration-200 ${
        collapsed ? "w-16" : "w-64"
      }`}
    >
      <div
        className={`flex h-14 shrink-0 items-center border-b border-slate-100 ${
          collapsed ? "justify-center px-2" : "justify-between px-3"
        }`}
      >
        {collapsed ? (
          toggle
        ) : (
          <>
            <Link
              href="/dashboard"
              className="flex items-center gap-2 font-bold text-slate-900"
            >
              <ShieldCheck className="h-6 w-6 text-emerald-600" />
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
          {!collapsed && <span className="ml-1">New scan</span>}
        </Button>
      </div>

      <div className="mt-3 shrink-0 px-2">
        <Suspense fallback={null}>
          <NavItems items={nav} collapsed={collapsed} />
        </Suspense>
      </div>

      {authed && (
        <div className="mt-3 min-h-0 flex-1 overflow-y-auto border-t border-slate-200 p-2">
          <div className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wide text-slate-400">
            {collapsed ? "" : "Recent scans"}
          </div>
          <RecentScansList iconOnly={collapsed} />
        </div>
      )}

      <div className="shrink-0 border-t border-slate-200 p-2">
        {authed && user ? (
          collapsed ? (
            <div className="flex justify-center">
              <Tooltip>
                <TooltipTrigger
                  render={
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={logout}
                      aria-label="Sign out"
                    >
                      <span className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-600 text-sm font-bold text-white">
                        {avatarInitial(user)}
                      </span>
                    </Button>
                  }
                />
                <TooltipContent side="right">
                  Sign out ({user.name || user.email})
                </TooltipContent>
              </Tooltip>
            </div>
          ) : (
            <div className="flex items-center gap-3 rounded-lg px-2 py-2">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-sm font-bold text-white">
                {avatarInitial(user)}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-slate-900">
                  {user.name || "AegisScan user"}
                </p>
                <p className="truncate text-xs text-slate-500">{user.email}</p>
              </div>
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
                    aria-label="Sign in"
                  >
                    <User className="h-5 w-5" />
                  </Button>
                }
              />
              <TooltipContent side="right">Sign in</TooltipContent>
            </Tooltip>
          </div>
        ) : (
          <Button
            variant="outline"
            size="sm"
            className="w-full"
            onClick={() => router.push("/login")}
          >
            Sign in
          </Button>
        )}
      </div>
    </aside>
  );
}
