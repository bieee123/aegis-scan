"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import {
  ArrowRight,
  BrainCircuit,
  Clock,
  Globe,
  ShieldAlert,
  ShieldCheck,
  Target,
} from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RecentScansList } from "@/components/dashboard/recent-scans-list";
import { formatRelative, formatUrlPreview, parseApiDate, scoreColor, severityClass } from "@/lib/format";
import type { FullReport } from "@/lib/types";

export default function DashboardHome() {
  const scans = useQuery({
    queryKey: ["dashboard-scans"],
    queryFn: () => api.listScans(10, "me"),
  });

  const latest = scans.data?.find(
    (s) => s.status === "COMPLETED" || s.status === "COMPLETED_WITH_WARNINGS",
  );

  const report = useQuery({
    queryKey: ["dashboard-latest-report", latest?.id],
    queryFn: () =>
      api.getScanReport(latest!.id, "full") as Promise<FullReport>,
    enabled: !!latest,
  });

  const full = report.data;
  const findings = full?.findings ?? [];
  const severityCounts = findings.reduce<Record<string, number>>(
    (acc, f) => {
      acc[f.severity] = (acc[f.severity] || 0) + 1;
      return acc;
    },
    {},
  );
  const topRisks = [...findings]
    .sort((a, b) => (a.cvss_score ?? 0) - (b.cvss_score ?? 0) || 0)
    .reverse()
    .slice(0, 5);
  const duration =
    latest?.started_at && latest?.completed_at
      ? Math.max(
          1,
          Math.round(
            ((parseApiDate(latest.completed_at)?.getTime() ?? 0) -
              (parseApiDate(latest.started_at)?.getTime() ?? 0)) /
              1000,
          ),
        )
      : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Overview of your scans and security posture.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Latest score
            </CardTitle>
            <ShieldCheck className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {latest ? (
              <>
                <span
                  className="text-3xl font-bold"
                  style={{ color: scoreColor(latest.security_score) }}
                >
                  {latest.security_score ?? "—"}
                </span>
                <p className="text-xs text-muted-foreground">
                  {formatUrlPreview(latest.recon_teaser?.url)} · {latest.profile}
                </p>
              </>
            ) : scans.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <p className="text-sm text-muted-foreground">No completed scans yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Findings
            </CardTitle>
            <ShieldAlert className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <span className="text-3xl font-bold text-foreground">
              {full ? findings.length : "—"}
            </span>
            <div className="mt-1 flex flex-wrap gap-1">
              {Object.entries(severityCounts).map(([sev, count]) => (
                <Badge
                  key={sev}
                  className={`border text-[10px] uppercase ${severityClass(sev)}`}
                >
                  {sev}: {count}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              AI analysis
            </CardTitle>
            <BrainCircuit className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {full?.ai ? (
              <>
                <span className="text-3xl font-bold text-foreground">
                  {full.ai.findings_analyzed}
                </span>
                <p className="text-xs text-muted-foreground">
                  findings analyzed · {full.ai.providers.join(", ") || "rule-based"}
                </p>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">Not yet available.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Last scan
            </CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {latest ? (
              <>
                <span className="text-3xl font-bold text-foreground">
                  {duration ? `${duration}s` : "—"}
                </span>
                <p className="text-xs text-muted-foreground">
                  {formatRelative(latest.created_at)} · {latest.status}
                </p>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">No scans yet.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-1">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Target className="h-4 w-4" />
                Recent scans
              </CardTitle>
            </CardHeader>
            <CardContent>
              <RecentScansList />
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldAlert className="h-4 w-4" />
                Top risks
              </CardTitle>
              {latest && (
                <Link
                  href={`/dashboard/scans/${latest.id}`}
                  className="inline-flex items-center text-xs font-medium text-emerald-700 hover:underline"
                >
                  View full report <ArrowRight className="ml-1 h-3.5 w-3.5" />
                </Link>
              )}
            </CardHeader>
            <CardContent className="space-y-2">
              {topRisks.length === 0 && (
                <p className="text-sm text-muted-foreground">
                  {full
                    ? "No findings in the latest scan."
                    : "Run a scan to see risks."}
                </p>
              )}
              {topRisks.map((f) => (
                <Link
                  key={f.id}
                  href={`/dashboard/scans/${latest?.id}?finding=${f.id}`}
                  className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2 hover:bg-muted"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <Globe className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <span className="truncate text-sm text-foreground">
                      {f.title}
                    </span>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    {f.cvss_score != null && (
                      <span className="text-xs font-mono text-muted-foreground">
                        CVSS {f.cvss_score.toFixed(1)}
                      </span>
                    )}
                    <Badge
                      className={`border text-[10px] uppercase ${severityClass(f.severity)}`}
                    >
                      {f.severity}
                    </Badge>
                  </div>
                </Link>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
