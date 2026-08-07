"use client";

import { useQuery } from "@tanstack/react-query";
import { History, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatRelative, formatUrlPreview, scoreColor } from "@/lib/format";
import type { ScanStatus } from "@/lib/types";

const STATUS_BADGE: Record<ScanStatus, string> = {
  QUEUED: "bg-slate-100 text-slate-700",
  INITIALIZING: "bg-slate-100 text-slate-700",
  RECON: "bg-slate-100 text-slate-700",
  SCANNING: "bg-slate-100 text-slate-700",
  ANALYZING: "bg-slate-100 text-slate-700",
  GENERATING_REPORT: "bg-slate-100 text-slate-700",
  COMPLETED: "bg-emerald-100 text-emerald-700",
  COMPLETED_WITH_WARNINGS: "bg-amber-100 text-amber-700",
  FAILED: "bg-red-100 text-red-700",
  CANCELLED: "bg-slate-100 text-slate-500",
};

export function RecentScans() {
  const { data, isLoading } = useQuery({
    queryKey: ["recent-scans"],
    queryFn: () => api.listScans(8),
  });

  return (
    <section className="w-full max-w-3xl">
      <div className="mb-3 flex items-center gap-2 text-sm font-medium text-slate-700">
        <History className="h-4 w-4" />
        Recent scans
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {isLoading &&
          Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20" />
          ))}
        {data?.map((s) => (
          <Card
            key={s.id}
            className="border-slate-200 transition-colors hover:border-slate-300"
          >
            <CardContent className="flex items-center justify-between gap-3 p-3">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-slate-900">
                  {formatUrlPreview(s.recon_teaser?.url)}
                </p>
                <p className="text-xs text-slate-500">
                  {formatRelative(s.created_at)} · {s.profile} scan
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {s.security_score != null && (
                  <span
                    className="inline-flex items-center gap-1 text-sm font-bold"
                    style={{ color: scoreColor(s.security_score) }}
                  >
                    <TrendingUp className="h-3.5 w-3.5" />
                    {s.security_score}
                  </span>
                )}
                <Badge
                  className={`text-[10px] ${STATUS_BADGE[s.status] || ""}`}
                >
                  {s.status}
                </Badge>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}
