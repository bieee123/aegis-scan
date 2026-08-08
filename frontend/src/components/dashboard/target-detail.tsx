"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Globe, ShieldCheck } from "lucide-react";
import { api, apiError } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDateTime, formatRelative, formatUrlPreview, scoreColor } from "@/lib/format";

export function TargetDetail({ targetId }: { targetId: string }) {
  const target = useQuery({
    queryKey: ["target", targetId],
    queryFn: () => api.getTarget(targetId),
    retry: false,
  });
  const { data: scans } = useQuery({
    queryKey: ["target-scans", targetId],
    queryFn: () => api.listScans(50, "me"),
  });

  const targetScans = (scans || []).filter((s) => {
    if (s.target_id === Number(targetId)) return true;
    if (!target.data) return false;
    const url = s.recon_teaser?.url;
    if (!url) return false;
    return (
      formatUrlPreview(url) ===
      formatUrlPreview(`https://${target.data.hostname}`)
    );
  });

  if (target.error) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
        {apiError(target.error)}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          href="/dashboard/projects"
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Projects
        </Link>
        <div className="flex items-center gap-2">
          <Globe className="h-5 w-5 text-muted-foreground" />
          <h1 className="truncate text-2xl font-bold text-foreground">
            {target.data?.hostname || `Target #${targetId}`}
          </h1>
        </div>
        <p className="mt-1 truncate text-sm text-muted-foreground">{target.data?.url}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Authorized</CardTitle>
          </CardHeader>
          <CardContent>
            {target.data ? (
              <Badge
                className={
                  target.data.authorization_confirmed
                    ? "bg-emerald-100 text-emerald-700"
                    : "bg-red-100 text-red-700"
                }
              >
                {target.data.authorization_confirmed ? "Confirmed" : "Not confirmed"}
              </Badge>
            ) : (
              <span className="text-sm text-muted-foreground">…</span>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Scans</CardTitle>
          </CardHeader>
          <CardContent>
            <span className="text-2xl font-bold text-foreground">
              {targetScans.length}
            </span>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Created</CardTitle>
          </CardHeader>
          <CardContent>
            <span className="text-sm text-foreground">
              {target.data ? formatDateTime(target.data.created_at) : "…"}
            </span>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Scan history</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {targetScans.map((s) => (
            <Link
              key={s.id}
              href={`/dashboard/scans/${s.id}`}
              className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2 hover:bg-muted"
            >
              <div className="flex min-w-0 items-center gap-2">
                <ShieldCheck className="h-4 w-4 shrink-0 text-muted-foreground" />
                <span className="text-sm text-foreground">
                  Scan #{s.id} · {s.profile}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {s.security_score != null && (
                  <span
                    className="text-sm font-semibold"
                    style={{ color: scoreColor(s.security_score) }}
                  >
                    {s.security_score}
                  </span>
                )}
                <span className="text-xs text-muted-foreground">
                  {formatRelative(s.created_at)}
                </span>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </div>
            </Link>
          ))}
          {scans && targetScans.length === 0 && (
            <p className="text-sm text-muted-foreground">No scans for this target yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
