"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
  StatCard,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminOverviewPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => api.adminOverview(),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  const maxTraffic = Math.max(1, ...data.traffic.map((t) => t.count));

  return (
    <>
      <AdminPageHeader
        title="Platform overview"
        subtitle="Cross-tenant platform health and usage."
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Users"
          value={data.totals.users}
          hint={`+${data.totals.new_users_week} in last 7 days`}
        />
        <StatCard
          label="Projects"
          value={data.totals.projects}
          hint={`${data.totals.targets} targets`}
        />
        <StatCard
          label="Scans"
          value={data.totals.scans}
          hint={`+${data.totals.new_scans_week} in last 7 days`}
        />
        <StatCard
          label="Running now"
          value={data.running_scans}
          hint="Queued or in progress"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Scan status distribution</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {Object.entries(data.status_distribution).length === 0 && (
              <EmptyNote>No scans yet.</EmptyNote>
            )}
            {Object.entries(data.status_distribution).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between text-sm">
                <Badge variant="outline" className="text-[10px]">
                  {status}
                </Badge>
                <span className="font-medium text-foreground">{count}</span>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">AI mode distribution</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {Object.entries(data.ai_mode_distribution).length === 0 && (
              <EmptyNote>No AI usage data yet.</EmptyNote>
            )}
            {Object.entries(data.ai_mode_distribution).map(([mode, count]) => (
              <div key={mode} className="flex items-center justify-between text-sm">
                <Badge variant="outline" className="text-[10px]">
                  {mode}
                </Badge>
                <span className="font-medium text-foreground">{count}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Scan traffic (last 14 days)</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex h-32 items-end gap-1">
            {data.traffic.map((t) => (
              <div
                key={t.date}
                title={`${t.date}: ${t.count} scan${t.count === 1 ? "" : "s"}`}
                className="flex h-full flex-1 items-end"
              >
                <div
                  className="w-full rounded-t bg-emerald-500/70"
                  style={{
                    height: `${(t.count / maxTraffic) * 100}%`,
                    minHeight: t.count > 0 ? "4px" : "0",
                  }}
                />
              </div>
            ))}
          </div>
          <div className="mt-1 flex justify-between text-[10px] text-muted-foreground">
            <span>{data.traffic[0]?.date}</span>
            <span>{data.traffic[data.traffic.length - 1]?.date}</span>
          </div>
        </CardContent>
      </Card>
    </>
  );
}
