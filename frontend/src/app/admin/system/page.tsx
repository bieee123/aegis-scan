"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
  StatCard,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

function formatBytes(value: number | null): string {
  if (value == null) return "—";
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  if (value < 1024 * 1024 * 1024) return `${(value / (1024 * 1024)).toFixed(1)} MB`;
  return `${(value / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export default function AdminSystemPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-system"],
    queryFn: () => api.adminSystem(),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  return (
    <>
      <AdminPageHeader
        title="System & infra health"
        subtitle="Queue, worker, database and storage status."
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Queued scans" value={data.queue_length} />
        <StatCard label="Active scans" value={data.active_scans} />
        <StatCard label="Total scans" value={data.total_scans} />
        <StatCard
          label="Last scan"
          value={data.last_scan_at ? formatDateTime(data.last_scan_at) : "—"}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Infrastructure</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div className="flex items-center justify-between gap-3">
              <span className="text-muted-foreground">Worker</span>
              <Badge variant="outline" className="text-[10px]">
                {data.worker.status}
              </Badge>
            </div>
            {data.worker.note && (
              <p className="text-xs text-muted-foreground">{data.worker.note}</p>
            )}
            <div className="flex items-center justify-between gap-3">
              <span className="text-muted-foreground">Database size</span>
              <span className="font-medium text-foreground">
                {formatBytes(data.database.size_bytes)}
              </span>
            </div>
            <div className="flex items-center justify-between gap-3">
              <span className="text-muted-foreground">Reports</span>
              <span className="text-xs text-muted-foreground">
                {data.reports.storage}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Scans by status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {Object.entries(data.scans_by_status).length === 0 && (
              <EmptyNote>No scans yet.</EmptyNote>
            )}
            {Object.entries(data.scans_by_status).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between text-sm">
                <Badge variant="outline" className="text-[10px]">
                  {status}
                </Badge>
                <span className="font-medium text-foreground">{count}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
