"use client";

import { useCallback, useEffect, useState } from "react";
import { AdminSidebar } from "@/components/admin/admin-sidebar";

const ADMIN_SIDEBAR_KEY = "aegisscan.admin.sidebar";

export function AdminShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(window.localStorage.getItem(ADMIN_SIDEBAR_KEY) === "collapsed");
  }, []);

  const toggle = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem(ADMIN_SIDEBAR_KEY, next ? "collapsed" : "full");
      return next;
    });
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <AdminSidebar collapsed={collapsed} onToggle={toggle} />
      <main className="min-w-0 flex-1 overflow-y-auto p-6">
        <div className="mx-auto w-full max-w-6xl space-y-6">{children}</div>
      </main>
    </div>
  );
}
