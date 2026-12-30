"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { AdminShell } from "@/components/admin/admin-shell";
import { useAuthStatus, useStoredUser } from "@/lib/use-auth";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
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

  return <AdminShell>{children}</AdminShell>;
}
