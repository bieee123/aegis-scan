"use client";

import { useCallback, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  CheckCircle2,
  Loader2,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Send,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { clearAuth, api, apiError, getSessionId, clearSessionId } from "@/lib/api";
import { RecentScansList } from "@/components/dashboard/recent-scans-list";
import { NavItems, type NavItem } from "@/components/dashboard/nav-items";
import { STAGE_LABELS, PROGRESS_BY_STAGE } from "@/lib/format";
import type { ScanProfile } from "@/lib/types";

type SidebarState = "full" | "icon" | "hidden";

const SIDEBAR_KEY = "aegisscan.sidebar";

const NAV: NavItem[] = [
  { href: "/dashboard", label: "Home", icon: "home" },
  { href: "/dashboard/projects", label: "Projects", icon: "projects" },
  { href: "/dashboard/settings", label: "Settings", icon: "settings" },
  { href: "/dashboard/settings/ai", label: "AI Settings", icon: "ai" },
  { href: "/dashboard/settings/security", label: "Security", icon: "security" },
];

function NewScanPanel({ onCreated }: { onCreated: (id: number) => void }) {
  const [url, setUrl] = useState("");
  const [profile, setProfile] = useState<ScanProfile>("quick");
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const [stageMsgs, setStageMsgs] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const revealedRef = useRef<Set<string>>(new Set());

  const submit = async () => {
    if (running) return;
    const trimmed = url.trim();
    let parsed: URL;
    try {
      parsed = new URL(trimmed);
      if (!/^https?:$/.test(parsed.protocol)) throw new Error();
    } catch {
      setError("Enter a valid HTTP(S) URL.");
      return;
    }
    setError(null);
    setRunning(true);
    setProgress(0);
    setStageMsgs([]);
    revealedRef.current = new Set();

    const sessionId = getSessionId();
    let scanId: number;
    try {
      const created = await api.createAnonymousScan({
        url: parsed.toString(),
        profile,
        anonymous_session_id: sessionId,
      });
      scanId = created.id;
      if (sessionId) {
        await api.claim(sessionId);
        clearSessionId();
      }
    } catch (err) {
      setError(apiError(err));
      setRunning(false);
      return;
    }

    const finalize = () => {
      setProgress(100);
      setRunning(false);
      onCreated(scanId);
    };

    const poll = async () => {
      try {
        const job = await api.getJob(scanId);
        const stages = job.stages || [];
        for (const s of stages) {
          if (s.status === "pending") continue;
          if (revealedRef.current.has(s.stage)) continue;
          revealedRef.current.add(s.stage);
          setProgress(PROGRESS_BY_STAGE[s.stage] ?? job.progress);
          setStageMsgs((prev) => [...prev, STAGE_LABELS[s.stage] || s.stage]);
          await new Promise((r) => setTimeout(r, 450));
        }
        setProgress(job.progress);
        if (["COMPLETED", "COMPLETED_WITH_WARNINGS"].includes(job.status)) {
          finalize();
          return;
        }
        if (job.status === "FAILED") {
          setError(job.message || "The scan failed.");
          setRunning(false);
          return;
        }
      } catch {
        // keep polling
      }
      setTimeout(poll, 700);
    };
    setTimeout(poll, 250);
  };

  return (
    <div className="mx-auto w-full max-w-2xl space-y-4">
      <div>
        <h2 className="text-xl font-bold text-slate-900">New scan</h2>
        <p className="text-sm text-slate-600">
          Enter a URL to scan. The scan will be attached directly to your
          account.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
        className="flex gap-2"
      >
        <Select
          value={profile}
          onValueChange={(v) => setProfile(v as ScanProfile)}
          disabled={running}
        >
          <SelectTrigger className="w-32 text-xs">
            <SelectValue placeholder="Profile" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="quick">Quick</SelectItem>
            <SelectItem value="standard">Standard</SelectItem>
          </SelectContent>
        </Select>
        <Input
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com"
          disabled={running}
        />
        <Button type="submit" disabled={running || !url.trim()}>
          {running ? (
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <Send className="mr-2 h-4 w-4" />
          )}
          Scan
        </Button>
      </form>

      {stageMsgs.length > 0 && (
        <div className="space-y-2 rounded-lg border border-slate-200 bg-white p-4">
          {stageMsgs.map((s, i) => (
            <div key={i} className="flex items-center gap-2 text-sm text-slate-700">
              {i === stageMsgs.length - 1 && running ? (
                <Loader2 className="h-4 w-4 animate-spin text-slate-400" />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              )}
              {s}
            </div>
          ))}
          {running && <Progress value={progress} className="h-1.5" />}
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          <XCircle className="h-4 w-4" />
          {error}
        </div>
      )}
    </div>
  );
}

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [sidebar, setSidebar] = useState<SidebarState>(() => {
    if (typeof window === "undefined") return "full";
    const saved = window.localStorage.getItem(SIDEBAR_KEY) as SidebarState | null;
    return saved && ["full", "icon", "hidden"].includes(saved) ? saved : "full";
  });
  const [newScanOpen, setNewScanOpen] = useState(false);

  const cycleSidebar = () => {
    setSidebar((prev) => {
      const next: SidebarState =
        prev === "full" ? "icon" : prev === "icon" ? "hidden" : "full";
      window.localStorage.setItem(SIDEBAR_KEY, next);
      return next;
    });
  };

  const openNewScan = () => {
    setNewScanOpen(true);
    router.push("/dashboard");
  };

  const onCreated = useCallback(
    (id: number) => {
      setNewScanOpen(false);
      router.push(`/dashboard/scans/${id}`);
    },
    [router],
  );

  const logout = () => {
    clearAuth();
    router.replace("/");
    router.refresh();
  };

  const showLabels = sidebar === "full";
  const collapsed = sidebar === "icon";

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <aside
        className={`flex flex-col border-r border-slate-200 bg-white transition-all duration-200 ${
          sidebar === "hidden" ? "w-0 border-r-0" : collapsed ? "w-16" : "w-64"
        }`}
      >
        <div
          className={`flex items-center gap-2 px-3 py-4 ${
            sidebar === "hidden" ? "hidden" : ""
          }`}
        >
          {showLabels ? (
            <>
              <Link
                href="/dashboard"
                className="flex items-center gap-2 font-bold text-slate-900"
              >
                <ShieldCheck className="h-6 w-6 text-emerald-600" />
                AegisScan
              </Link>
            </>
          ) : (
            <Link href="/dashboard" className="mx-auto">
              <ShieldCheck className="h-6 w-6 text-emerald-600" />
            </Link>
          )}
        </div>

        {sidebar !== "hidden" && (
          <>
            <div className="px-2">
              <Button
                variant="default"
                size="sm"
                className="w-full"
                onClick={openNewScan}
              >
                <span className={collapsed ? "mx-auto" : ""}>+</span>
                {!collapsed && <span className="ml-1">New Scan</span>}
              </Button>
            </div>

            <div className="mt-3 flex-1 overflow-y-auto px-2">
              <NavItems items={NAV} collapsed={collapsed} />
            </div>

            <div className="border-t border-slate-200 p-2">
              <div className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wide text-slate-400">
                {showLabels ? "Recent scans" : ""}
              </div>
              <RecentScansList iconOnly={collapsed} />
            </div>
          </>
        )}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center gap-3 border-b border-slate-200 bg-white px-4">
          <Tooltip>
            <TooltipTrigger
              render={
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={cycleSidebar}
                  aria-label="Toggle sidebar"
                >
                  {sidebar === "hidden" ? (
                    <Menu className="h-5 w-5" />
                  ) : sidebar === "full" ? (
                    <PanelLeftClose className="h-5 w-5" />
                  ) : (
                    <PanelLeftOpen className="h-5 w-5" />
                  )}
                </Button>
              }
            />
            <TooltipContent>Toggle sidebar</TooltipContent>
          </Tooltip>

          <div className="ml-auto flex items-center gap-2">
            <Badge variant="outline" className="text-[10px] text-slate-500">
              {newScanOpen ? "New scan" : "Dashboard"}
            </Badge>
            <Tooltip>
              <TooltipTrigger
                render={
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={logout}
                    aria-label="Sign out"
                  >
                    <LogOut className="h-5 w-5" />
                  </Button>
                }
              />
              <TooltipContent>Sign out</TooltipContent>
            </Tooltip>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">
          {newScanOpen ? (
            <NewScanPanel onCreated={onCreated} />
          ) : (
            <div className="flex min-h-full flex-col">{children}</div>
          )}
        </main>
      </div>
    </div>
  );
}
