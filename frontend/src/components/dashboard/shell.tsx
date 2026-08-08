"use client";

import { useCallback, useEffect, useState } from "react";
import { Sidebar } from "@/components/dashboard/sidebar";

const SIDEBAR_KEY = "aegisscan.sidebar";

export function DashboardShell({
  children,
  padded = true,
}: {
  children: React.ReactNode;
  padded?: boolean;
}) {
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(window.localStorage.getItem(SIDEBAR_KEY) === "collapsed");
  }, []);

  const toggle = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem(SIDEBAR_KEY, next ? "collapsed" : "full");
      return next;
    });
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar collapsed={collapsed} onToggle={toggle} />
      <main
        className={`flex min-w-0 flex-1 flex-col ${
          padded ? "overflow-y-auto p-6" : "overflow-hidden"
        }`}
      >
        {padded ? <div className="flex min-h-full flex-col">{children}</div> : children}
      </main>
    </div>
  );
}
