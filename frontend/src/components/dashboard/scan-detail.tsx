"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  BrainCircuit,
  ChevronDown,
  ChevronRight,
  Code2,
  Download,
  FileJson,
  FileText,
  Globe,
  Lock,
  Network,
  ShieldAlert,
  Waypoints,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip as ChartTooltip,
} from "recharts";
import { api, apiError, downloadBlob } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  formatDateTime,
  formatRelative,
  formatUrlPreview,
  scoreColor,
  severityClass,
  severityColor,
} from "@/lib/format";
import type {
  AiAnalysisOut,
  FindingOut,
  FullReport,
  ScanOut,
  ScanStatus,
} from "@/lib/types";

interface ReconHttp {
  url?: string;
  final_url?: string;
  status_code?: number;
  http_version?: string;
  content_type?: string;
  server?: string;
  response_time_ms?: number;
  title?: string;
  redirect_chain?: string[];
  headers?: Record<string, string>;
}

interface ReconCookie {
  name?: string;
  http_only?: boolean;
  secure?: boolean;
  same_site?: string;
}

interface Recon {
  http?: ReconHttp;
  dns?: { hostname?: string; ipv4?: string[]; ipv6?: string[] };
  tls?: {
    available?: boolean;
    tls_version?: string;
    hostname?: string;
    port?: number;
    subject?: string;
    issuer?: string;
    not_before?: string;
    not_after?: string;
  };
  headers?: { security_headers_found?: string[] };
  cookies?: { cookies?: ReconCookie[] };
  cors?: Record<string, string | undefined>;
  technology?: { technologies?: Record<string, string> };
}

const STATUS_BADGE: Record<ScanStatus, string> = {
  QUEUED: "bg-muted text-foreground",
  INITIALIZING: "bg-muted text-foreground",
  RECON: "bg-blue-100 text-blue-700",
  SCANNING: "bg-blue-100 text-blue-700",
  ANALYZING: "bg-blue-100 text-blue-700",
  GENERATING_REPORT: "bg-blue-100 text-blue-700",
  COMPLETED: "bg-emerald-100 text-emerald-700",
  COMPLETED_WITH_WARNINGS: "bg-amber-100 text-amber-700",
  FAILED: "bg-red-100 text-red-700",
  CANCELLED: "bg-muted text-muted-foreground",
};

const SEVERITY_RANK: Record<string, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
};

export function ScanDetail({ scanId }: { scanId: string }) {
  const [selectedFinding, setSelectedFinding] = useState<number | null>(null);
  const [downloading, setDownloading] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState("overview");

  const scan = useQuery({
    queryKey: ["scan", scanId],
    queryFn: () => api.getScan(scanId, "full") as Promise<ScanOut>,
  });
  const findings = useQuery({
    queryKey: ["scan-findings", scanId],
    queryFn: () => api.listFindings(scanId, "full") as Promise<FindingOut[]>,
  });
  const report = useQuery({
    queryKey: ["scan-report", scanId],
    queryFn: () => api.getScanReport(scanId, "full"),
  });
  const aiStatus = useQuery({
    queryKey: ["scan-ai-status", scanId],
    queryFn: () => api.scanAiStatus(scanId),
    retry: false,
  });
  const job = useQuery({
    queryKey: ["scan-job", scanId],
    queryFn: () => api.getJob(scanId),
    retry: false,
  });

  const error =
    scan.error || findings.error || report.error
      ? apiError(scan.error || findings.error || report.error)
      : null;

  const scanData = scan.data;
  const findingsData = useMemo(
    () => findings.data ?? [],
    [findings.data],
  );
  const fullReport =
    report.data && "recon" in report.data ? (report.data as FullReport) : null;
  const recon = (fullReport?.recon ?? scanData?.recon ?? null) as Recon | null;
  const aiAnalyses: AiAnalysisOut[] = useMemo(
    () => fullReport?.ai_analyses ?? [],
    [fullReport],
  );
  const executiveSummary = aiAnalyses.find(
    (a) => a.analysis_type === "executive_summary",
  );

  const orderedAnalyses = useMemo(() => {
    return [...aiAnalyses].sort((a, b) => {
      if (a.analysis_type === "executive_summary") return -1;
      if (b.analysis_type === "executive_summary") return 1;
      return 0;
    });
  }, [aiAnalyses]);

  const topFindings = useMemo(() => {
    return [...findingsData]
      .sort(
        (a, b) =>
          (SEVERITY_RANK[a.severity.toLowerCase()] ?? 9) -
          (SEVERITY_RANK[b.severity.toLowerCase()] ?? 9),
      )
      .slice(0, 5);
  }, [findingsData]);

  const sortedFindings = useMemo(() => {
    return [...findingsData].sort(
      (a, b) =>
        (SEVERITY_RANK[a.severity.toLowerCase()] ?? 9) -
          (SEVERITY_RANK[b.severity.toLowerCase()] ?? 9) ||
        a.title.localeCompare(b.title),
    );
  }, [findingsData]);

  const severityChart = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const f of findingsData) counts[f.severity] = (counts[f.severity] || 0) + 1;
    return Object.entries(counts).map(([name, value]) => ({ name, value }));
  }, [findingsData]);

  const download = async (format: "json" | "web" | "pdf") => {
    setDownloading(format);
    try {
      const blob = await api.downloadReport(scanId, format);
      downloadBlob(blob, `aegisscan-report-${scanId}.${format === "pdf" ? "pdf" : format === "json" ? "json" : "html"}`);
    } finally {
      setDownloading(null);
    }
  };

  if (error) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-8">
      <div className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h1 className="truncate text-xl font-bold text-foreground">
              {formatUrlPreview(recon?.http?.url)}
            </h1>
            {scanData && (
              <Badge className={STATUS_BADGE[scanData.status] || ""}>
                {scanData.status}
              </Badge>
            )}
          </div>
          <p className="mt-0.5 text-xs text-muted-foreground">
            created {scanData ? formatRelative(scanData.created_at) : "…"}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => download("web")}
            disabled={downloading === "web"}
          >
            <FileText className="mr-1.5 h-4 w-4" />
            {downloading === "web" ? "…" : "Web report"}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => download("pdf")}
            disabled={downloading === "pdf"}
          >
            <Download className="mr-1.5 h-4 w-4" />
            {downloading === "pdf" ? "…" : "PDF"}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => download("json")}
            disabled={downloading === "json"}
          >
            <FileJson className="mr-1.5 h-4 w-4" />
            {downloading === "json" ? "…" : "JSON"}
          </Button>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList variant="line" className="mb-6 flex flex-wrap gap-4">
          <TabsTrigger value="overview" className="text-base">
            Overview
          </TabsTrigger>
          <TabsTrigger value="findings" className="text-base">
            Findings
          </TabsTrigger>
          <TabsTrigger value="recon" className="text-base">
            Recon
          </TabsTrigger>
          <TabsTrigger value="ai" className="text-base">
            AI Analysis
          </TabsTrigger>
          <TabsTrigger value="evidence" className="text-base">
            Raw Evidence
          </TabsTrigger>
          <TabsTrigger value="timeline" className="text-base">
            Timeline
          </TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          <div className="grid max-w-5xl gap-4 lg:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Security score
                </CardTitle>
              </CardHeader>
              <CardContent>
                {scanData ? (
                  <div
                    className="text-4xl font-bold"
                    style={{ color: scoreColor(scanData.security_score) }}
                  >
                    {scanData.security_score ?? "—"}
                  </div>
                ) : (
                  <Skeleton className="h-10 w-16" />
                )}
                <p className="mt-1 text-xs text-muted-foreground">out of 100</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Severity breakdown
                </CardTitle>
              </CardHeader>
              <CardContent>
                {severityChart.length > 0 ? (
                  <div className="flex items-center gap-4">
                    <div className="h-24 w-24 shrink-0">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={severityChart}
                            dataKey="value"
                            nameKey="name"
                            innerRadius={26}
                            outerRadius={44}
                            paddingAngle={2}
                          >
                            {severityChart.map((entry) => (
                              <Cell key={entry.name} fill={severityColor(entry.name)} />
                            ))}
                          </Pie>
                          <ChartTooltip />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="min-w-0 space-y-1">
                      {severityChart.map((e) => (
                        <div
                          key={e.name}
                          className="flex items-center gap-2 text-xs"
                        >
                          <span
                            className="h-2.5 w-2.5 shrink-0 rounded-sm"
                            style={{ background: severityColor(e.name) }}
                          />
                          <span className="capitalize text-muted-foreground">{e.name}</span>
                          <span className="font-semibold text-foreground">
                            {e.value}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No findings.</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Scan meta
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <Row label="Profile" value={scanData?.profile || "—"} />
                <Row label="Started" value={formatDateTime(scanData?.started_at || null)} />
                <Row label="Completed" value={formatDateTime(scanData?.completed_at || null)} />
                <Row label="Target URL" value={recon?.http?.url || "—"} />
              </CardContent>
            </Card>
          </div>

          {executiveSummary && (
            <Card className="border-emerald-200 bg-emerald-500/15/40">
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm text-emerald-800">
                  <BrainCircuit className="h-4 w-4" /> Executive summary
                  <Badge variant="outline" className="ml-auto text-[10px]">
                    {executiveSummary.provider}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {executiveSummary.summary && (
                  <p className="whitespace-pre-wrap text-emerald-900">
                    {executiveSummary.summary}
                  </p>
                )}
                {executiveSummary.impact && (
                  <p className="whitespace-pre-wrap text-xs text-emerald-800">
                    <span className="font-medium">Impact: </span>
                    {executiveSummary.impact}
                  </p>
                )}
                {executiveSummary.remediation && (
                  <p className="whitespace-pre-wrap text-xs text-emerald-800">
                    <span className="font-medium">Remediation: </span>
                    {executiveSummary.remediation}
                  </p>
                )}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldAlert className="h-4 w-4" />
                Top findings ({findingsData.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-1.5">
              {topFindings.map((f) => (
                <div
                  key={f.id}
                  className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ background: severityColor(f.severity) }}
                    />
                    <span className="truncate text-sm text-foreground">{f.title}</span>
                  </div>
                  <Badge className={`border text-[10px] uppercase ${severityClass(f.severity)}`}>
                    {f.severity}
                  </Badge>
                </div>
              ))}
              {findingsData.length > 0 && (
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-2"
                  onClick={() => setActiveTab("findings")}
                >
                  View all findings
                  <ChevronRight className="h-4 w-4" />
                </Button>
              )}
            </CardContent>
          </Card>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Technologies</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(recon?.technology?.technologies || {}).map(
                    ([name, version]) => (
                      <Badge key={name} variant="secondary">
                        {name}
                        {version ? ` ${version}` : ""}
                      </Badge>
                    ),
                  )}
                  {Object.keys(recon?.technology?.technologies || {}).length === 0 && (
                    <p className="text-sm text-muted-foreground">None detected.</p>
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Security headers</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {(recon?.headers?.security_headers_found || []).map((h: string) => (
                    <Badge key={h} variant="outline" className="font-mono text-xs">
                      {h}
                    </Badge>
                  ))}
                  {(!recon?.headers?.security_headers_found ||
                    recon.headers.security_headers_found.length === 0) && (
                    <p className="text-sm text-muted-foreground">None found.</p>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="findings" className="space-y-3">
          {findingsData.length === 0 && (
            <p className="text-sm text-muted-foreground">No findings for this scan.</p>
          )}
          {sortedFindings.map((f) => {
            const open = selectedFinding === f.id;
            return (
              <Card key={f.id}>
                <CardContent className="p-4">
                  <button
                    className="flex w-full items-center justify-between gap-3 text-left"
                    onClick={() => setSelectedFinding(open ? null : f.id)}
                  >
                    <div className="flex min-w-0 items-center gap-2">
                      {open ? (
                        <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />
                      ) : (
                        <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
                      )}
                      <span className="font-medium text-foreground">{f.title}</span>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      {f.cvss_score != null && (
                        <span className="font-mono text-xs text-muted-foreground">
                          CVSS {f.cvss_score.toFixed(1)}
                        </span>
                      )}
                      <Badge className={`border text-[10px] uppercase ${severityClass(f.severity)}`}>
                        {f.severity}
                      </Badge>
                    </div>
                  </button>

                  {open && (
                    <div className="mt-3 space-y-3 border-t border-border pt-3 text-sm">
                      <div className="flex flex-wrap gap-2 text-xs">
                        <Badge variant="outline">{f.category}</Badge>
                        <Badge variant="outline">conf: {f.confidence}</Badge>
                        <Badge variant="outline">src: {f.source}</Badge>
                        <Badge variant="outline" className="font-mono">
                          {f.fingerprint}
                        </Badge>
                      </div>
                      {f.description && <Section title="Description" body={f.description} />}
                      {f.impact && <Section title="Impact" body={f.impact} />}
                      {f.remediation && <Section title="Remediation" body={f.remediation} />}
                      {f.evidence && (
                        <div>
                          <p className="mb-1 font-medium text-foreground">Evidence</p>
                          <pre className="overflow-x-auto rounded-md bg-muted p-3 font-mono text-xs text-foreground">
                            {JSON.stringify(f.evidence, null, 2)}
                          </pre>
                        </div>
                      )}
                      {aiAnalyses.find((a) => a.finding_id === f.id) && (
                        <div className="rounded-md border border-emerald-100 bg-emerald-500/15/50 p-3">
                          <p className="mb-1 flex items-center gap-1.5 font-medium text-emerald-800">
                            <BrainCircuit className="h-4 w-4" /> AI analysis
                          </p>
                          {(() => {
                            const a = aiAnalyses.find((x) => x.finding_id === f.id);
                            return (
                              <p className="text-xs text-emerald-900">{a?.summary || "No summary."}</p>
                            );
                          })()}
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </TabsContent>

        <TabsContent value="recon" className="space-y-6">
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Globe className="h-4 w-4" /> HTTP
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <Row label="URL" value={recon?.http?.url} />
                <Row label="Final URL" value={recon?.http?.final_url} />
                <Row label="Status" value={recon?.http?.status_code} />
                <Row label="Server" value={recon?.http?.server} />
                <Row label="Title" value={recon?.http?.title} />
                <Row label="HTTP version" value={recon?.http?.http_version} />
                <Row label="Content type" value={recon?.http?.content_type} />
                <Row label="Response time" value={recon?.http?.response_time_ms != null ? `${recon.http.response_time_ms}ms` : null} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Network className="h-4 w-4" /> DNS
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <Row label="Hostname" value={recon?.dns?.hostname} />
                <Row label="IPv4" value={(recon?.dns?.ipv4 || []).join(", ")} />
                <Row label="IPv6" value={(recon?.dns?.ipv6 || []).join(", ")} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Lock className="h-4 w-4" /> TLS
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <Row label="Available" value={recon?.tls?.available} />
                <Row label="Version" value={recon?.tls?.tls_version} />
                <Row label="Hostname" value={recon?.tls?.hostname} />
                <Row label="Port" value={recon?.tls?.port} />
                <Row label="Subject" value={recon?.tls?.subject} />
                <Row label="Issuer" value={recon?.tls?.issuer} />
                <Row label="Not before" value={recon?.tls?.not_before} />
                <Row label="Not after" value={recon?.tls?.not_after} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Waypoints className="h-4 w-4" /> CORS
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <Row label="Allow origin" value={recon?.cors?.["access-control-allow-origin"]} />
                <Row label="Allow credentials" value={recon?.cors?.["access-control-allow-credentials"]} />
                <Row label="Allow methods" value={recon?.cors?.["access-control-allow-methods"]} />
                <Row label="Allow headers" value={recon?.cors?.["access-control-allow-headers"]} />
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Technologies</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {Object.entries(recon?.technology?.technologies || {}).map(
                  ([name, version]) => (
                    <Badge key={name} variant="secondary">
                      {name}
                      {version ? ` ${version}` : ""}
                    </Badge>
                  ),
                )}
                {Object.keys(recon?.technology?.technologies || {}).length === 0 && (
                  <p className="text-sm text-muted-foreground">None detected.</p>
                )}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Security headers</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {(recon?.headers?.security_headers_found || []).map((h: string) => (
                  <Badge key={h} variant="outline" className="font-mono text-xs">
                    {h}
                  </Badge>
                ))}
                {(!recon?.headers?.security_headers_found ||
                  recon.headers.security_headers_found.length === 0) && (
                  <p className="text-sm text-muted-foreground">None found.</p>
                )}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Response headers</CardTitle>
            </CardHeader>
            <CardContent>
              <table className="w-full text-left text-xs">
                <tbody>
                  {Object.entries(recon?.http?.headers || {}).map(([k, v]) => (
                    <tr key={k} className="border-b border-border last:border-0">
                      <td className="py-1.5 pr-4 font-mono font-medium text-foreground">
                        {k}
                      </td>
                      <td className="py-1.5 font-mono text-muted-foreground">{v as string}</td>
                    </tr>
                  ))}
                  {Object.keys(recon?.http?.headers || {}).length === 0 && (
                    <tr>
                      <td className="py-1.5 text-muted-foreground">No headers captured.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Cookies</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 text-sm">
                {(recon?.cookies?.cookies || []).map((c, i: number) => (
                  <div key={i} className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2">
                    <span className="font-mono text-xs text-foreground">{c.name}</span>
                    <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                      <Badge variant="outline" className="text-[10px]">
                        {c.http_only ? "HttpOnly" : "no HttpOnly"}
                      </Badge>
                      <Badge variant="outline" className="text-[10px]">
                        {c.secure ? "Secure" : "no Secure"}
                      </Badge>
                      {c.same_site && (
                        <Badge variant="outline" className="text-[10px]">
                          SameSite {c.same_site}
                        </Badge>
                      )}
                    </div>
                  </div>
                ))}
                {(!recon?.cookies?.cookies || recon.cookies.cookies.length === 0) && (
                  <p className="text-sm text-muted-foreground">No cookies detected.</p>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="ai" className="space-y-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <BrainCircuit className="h-4 w-4" /> AI analysis status
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <Row label="Status" value={aiStatus.data?.status || "not available"} />
              <Row label="Findings analyzed" value={aiStatus.data?.findings_analyzed} />
              <Row label="Executive summary" value={aiStatus.data?.summary ? "yes" : "no"} />
              <Row label="Providers" value={aiStatus.data?.providers?.join(", ")} />
            </CardContent>
          </Card>

          {aiAnalyses.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No AI analyses available for this scan.
            </p>
          )}
          {orderedAnalyses.map((a) => (
            <Card key={a.id}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">
                  {a.analysis_type === "executive_summary"
                    ? "Executive summary"
                    : findingsData.find((f) => f.id === a.finding_id)?.title ??
                      "Finding analysis"}
                  <Badge variant="outline" className="ml-2 text-[10px]">
                    {a.provider}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {a.summary && <Section title="Summary" body={a.summary} />}
                {a.impact && <Section title="Impact" body={a.impact} />}
                {a.technical_analysis && (
                  <Section title="Technical analysis" body={a.technical_analysis} />
                )}
                {a.remediation && <Section title="Remediation" body={a.remediation} />}
                {a.priority && (
                  <p className="text-xs text-muted-foreground">
                    Priority: <span className="font-medium">{a.priority}</span>
                  </p>
                )}
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        <TabsContent value="evidence">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Code2 className="h-4 w-4" /> Raw recon data
              </CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="overflow-x-auto rounded-md bg-muted p-4 font-mono text-xs text-foreground">
                {JSON.stringify(recon, null, 2)}
              </pre>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="timeline">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">Scan timeline</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {job.data?.stages?.map((s) => (
                <div key={s.stage} className="flex items-center gap-3 text-sm">
                  <span
                    className={`h-2 w-2 rounded-full ${
                      s.status === "done"
                        ? "bg-emerald-500/15"
                        : s.status === "running"
                          ? "bg-blue-500"
                          : "bg-muted-foreground"
                    }`}
                  />
                  <span className="flex-1 capitalize text-foreground">
                    {s.stage.replace(/_/g, " ")}
                  </span>
                  <span className="text-xs uppercase text-muted-foreground">{s.status}</span>
                </div>
              ))}
              {job.data && (
                <div className="pt-2">
                  <Progress value={job.data.progress} className="h-1.5" />
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    {job.data.progress}% · {job.data.message || "Scan in progress"}
                  </p>
                </div>
              )}
              {!job.data && (
                <p className="text-sm text-muted-foreground">
                  No job timeline available. This scan completed synchronously.
                </p>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  if (value === null || value === undefined || value === "" || value === "—") {
    return (
      <div className="flex justify-between gap-4">
        <span className="text-muted-foreground">{label}</span>
        <span className="text-muted-foreground">—</span>
      </div>
    );
  }
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className="text-right font-medium text-foreground">{value}</span>
    </div>
  );
}

function Section({ title, body }: { title: string; body: string }) {
  return (
    <div>
      <p className="mb-1 font-medium text-foreground">{title}</p>
      <p className="whitespace-pre-wrap text-xs text-muted-foreground">{body}</p>
    </div>
  );
}
