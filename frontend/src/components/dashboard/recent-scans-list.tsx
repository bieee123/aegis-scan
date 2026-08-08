"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { formatUrlPreview, groupByDate, scoreColor } from "@/lib/format";
import type { ScanStatus } from "@/lib/types";

const STATUS_DOT: Record<ScanStatus, string> = {
  QUEUED: "bg-muted-foreground",
  INITIALIZING: "bg-muted-foreground",
  RECON: "bg-blue-500",
  SCANNING: "bg-blue-500",
  ANALYZING: "bg-blue-500",
  GENERATING_REPORT: "bg-blue-500",
  COMPLETED: "bg-emerald-500/150",
  COMPLETED_WITH_WARNINGS: "bg-amber-500",
  FAILED: "bg-red-500",
  CANCELLED: "bg-muted-foreground",
};

export function RecentScansList({ iconOnly }: { iconOnly?: boolean }) {
  const { data } = useQuery({
    queryKey: ["recent-scans"],
    queryFn: () => api.listScans(20, "me"),
  });

  const groups = data ? groupByDate(data) : [];

  if (iconOnly) {
    return (
      <div className="flex flex-col items-center gap-1 px-2">
        {data?.slice(0, 6).map((s) => (
          <Link
            key={s.id}
            href={`/dashboard/scans/${s.id}`}
            title={formatUrlPreview(s.recon_teaser?.url)}
            className="flex h-8 w-8 items-center justify-center rounded-lg hover:bg-accent"
          >
            <span
              className={`h-2 w-2 rounded-full ${STATUS_DOT[s.status] || "bg-muted-foreground"}`}
            />
          </Link>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {groups.map(
        (group) =>
          group.items.length > 0 && (
            <div key={group.label}>
              <p className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                {group.label}
              </p>
              <div className="space-y-0.5">
                {group.items.map((s) => (
                  <Link
                    key={s.id}
                    href={`/dashboard/scans/${s.id}`}
                    className="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-accent"
                  >
                    <span
                      className={`h-2 w-2 shrink-0 rounded-full ${STATUS_DOT[s.status] || "bg-muted-foreground"}`}
                    />
                    <span className="min-w-0 flex-1 truncate text-xs text-foreground">
                      {formatUrlPreview(s.recon_teaser?.url)}
                    </span>
                    {s.security_score != null && (
                      <span
                        className="shrink-0 text-[11px] font-semibold"
                        style={{ color: scoreColor(s.security_score) }}
                      >
                        {s.security_score}
                      </span>
                    )}
                  </Link>
                ))}
              </div>
            </div>
          ),
      )}
      {data && data.length === 0 && (
        <p className="px-2 text-xs text-muted-foreground">No scans yet.</p>
      )}
    </div>
  );
}
