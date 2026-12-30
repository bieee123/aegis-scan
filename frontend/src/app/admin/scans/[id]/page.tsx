"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Ban } from "lucide-react";
import { api, apiError } from "@/lib/api";
import { formatDateTime, stageLabel } from "@/lib/format";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
  StatCard,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

const ACTIVE_STATUSES = new Set([
  "QUEUED",
  "INITIALIZING",
  "RECON",
  "SCANNING",
  "ANALYZING",
  "GENERATING_REPORT",
]);

export default function AdminScanDetailPage() {
  const params = useParams<{ id: string }>();
  const scanId = params.id;
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-scan", scanId],
    queryFn: () => api.adminScan(scanId),
    refetchInterval: (query) =>
      query.state.data && ACTIVE_STATUSES.has(query.state.data.scan.status)
        ? 3000
        : false,
  });

  const cancel = useMutation({
    mutationFn: () => api.adminCancelScan(scanId),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["admin-scan", scanId] });
      queryClient.invalidateQueries({ queryKey: ["admin-scans"] });
      queryClient.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
    onError: (err) => setActionError(apiError(err)),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  const { scan, job, findings, scanner_errors } = data;
  const active = ACTIVE_STATUSES.has(scan.status);

  return (
    <>
      <Link
        href="/admin/scans"
        className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Scans
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <AdminPageHeader
          title={scan.target_url}
          subtitle={`Owner: ${scan.owner_email || (scan.anonymous ? "anonymous" : "—")} · created ${formatDateTime(scan.created_at)}`}
        />
        {active && (
          <Button
            variant="outline"
            size="sm"
            disabled={cancel.isPending}
            onClick={() => cancel.mutate()}
          >
            <Ban className="mr-1.5 h-4 w-4" />
            {cancel.isPending ? "Cancelling…" : "Cancel scan"}
          </Button>
        )}
      </div>
      {actionError && <ErrorNote error={actionError} />}

      <div className="grid gap-3 sm:grid-cols-4">
        <StatCard label="Status" value={scan.status} />
        <StatCard label="Profile" value={scan.profile} />
        <StatCard label="Security score" value={scan.security_score ?? "—"} />
        <StatCard label="AI mode" value={scan.ai_mode || "—"} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Job progress</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {!job && <EmptyNote>No job record for this scan.</EmptyNote>}
            {job && (
              <>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">Status</span>
                  <Badge variant="outline" className="text-[10px]">
                    {job.status}
                  </Badge>
                </div>
                <Progress value={job.progress} className="h-1.5" />
                <p className="text-[11px] text-muted-foreground">
                  {job.progress}% · {job.message || "—"}
                </p>
                {job.stages && (
                  <div className="mt-2 space-y-1">
                    {job.stages.map((s) => (
                      <div
                        key={s.stage}
                        className="flex items-center justify-between text-xs"
                      >
                        <span className="text-foreground">{stageLabel(s.stage)}</span>
                        <span className="uppercase text-muted-foreground">{s.status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Scanner errors & AI metadata</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5 text-xs">
            <p className="text-muted-foreground">
              AI analyses: <span className="font-medium text-foreground">{data.ai_analyses_count}</span>
            </p>
            <p className="text-muted-foreground">
              AI requested:{" "}
              <span className="font-medium text-foreground">
                {scan.ai_provider_requested
                  ? `${scan.ai_provider_requested}${scan.ai_model_requested ? ` / ${scan.ai_model_requested}` : ""} (${scan.ai_key_source || "auto"})`
                  : "platform default"}
              </span>
            </p>
            {Object.entries(scanner_errors).length === 0 ? (
              <EmptyNote>No scanner errors recorded.</EmptyNote>
            ) : (
              Object.entries(scanner_errors).map(([scanner, message]) => (
                <p key={scanner} className="rounded-md border border-border px-2 py-1">
                  <span className="font-mono font-medium text-foreground">{scanner}</span>
                  <span className="text-muted-foreground"> — {message}</span>
                </p>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Findings ({findings.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-1.5">
          {findings.length === 0 && <EmptyNote>No findings.</EmptyNote>}
          {findings.map((f) => (
            <div
              key={f.id}
              className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2 text-sm"
            >
              <span className="min-w-0 flex-1 truncate text-foreground">{f.title}</span>
              <span className="shrink-0 text-xs text-muted-foreground">{f.category}</span>
              <Badge variant="outline" className="shrink-0 text-[10px] uppercase">
                {f.severity}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>
    </>
  );
}
