"use client";

import { useQuery } from "@tanstack/react-query";
import { Mail, ShieldCheck, User } from "lucide-react";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDateTime } from "@/lib/format";

export default function SettingsPage() {
  const { data: user, isLoading } = useQuery({
    queryKey: ["me"],
    queryFn: () => api.me(),
    retry: false,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-600">
          Your account details and preferences.
        </p>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Account</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-slate-400" />
            <span className="text-slate-500">Name:</span>
            <span className="font-medium text-slate-800">
              {user?.name || "—"}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Mail className="h-4 w-4 text-slate-400" />
            <span className="text-slate-500">Email:</span>
            <span className="font-medium text-slate-800">
              {user?.email || (isLoading ? "…" : "—")}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-slate-400" />
            <span className="text-slate-500">Role:</span>
            <span className="font-medium capitalize text-slate-800">
              {user?.role || "—"}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Joined:</span>
            <span className="font-medium text-slate-800">
              {user ? formatDateTime(user.created_at) : "—"}
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
