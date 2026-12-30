"use client";

import { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Loader2, ShieldCheck } from "lucide-react";
import { useAuthStatus, useStoredUser } from "@/lib/use-auth";

const ADMIN_NAV = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/projects", label: "Projects" },
  { href: "/admin/scans", label: "Scans" },
  { href: "/admin/ai-providers", label: "AI Providers" },
  { href: "/admin/schedules", label: "Schedules" },
  { href: "/admin/security", label: "Security" },
  { href: "/admin/system", label: "System" },
  { href: "/admin/audit-log", label: "Audit Log" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const status = useAuthStatus();
  const user = useStoredUser();
  const allowed = status === "authed" && user?.role === "SUPER_ADMIN";

  useEffect(() => {
    if (status === "guest") router.replace("/login");
    else if (status === "authed" && user && user.role !== "SUPER_ADMIN") {
      router.replace("/dashboard");
    }
  }, [status, user, router]);

  if (!allowed) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-muted">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="border-b border-border bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
          <Link
            href="/admin"
            className="flex items-center gap-2 font-bold text-foreground"
          >
            <ShieldCheck className="h-5 w-5 text-emerald-500" />
            Admin
          </Link>
          <nav className="flex min-w-0 flex-1 flex-wrap items-center gap-1 text-sm">
            {ADMIN_NAV.map((item) => {
              const active =
                item.href === "/admin"
                  ? pathname === "/admin"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-md px-2 py-1 font-medium transition-colors ${
                    active
                      ? "bg-emerald-500/15 text-emerald-600"
                      : "text-muted-foreground hover:bg-accent hover:text-foreground"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <Link
            href="/dashboard"
            className="text-xs font-medium text-muted-foreground hover:text-foreground"
          >
            Back to dashboard
          </Link>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 p-4 sm:p-6">
        {children}
      </main>
    </div>
  );
}
