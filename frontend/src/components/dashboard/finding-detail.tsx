"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  BrainCircuit,
  ChevronRight,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { api, apiError } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { formatUrlPreview, severityClass } from "@/lib/format";
import type { FindingOut } from "@/lib/types";

export function FindingDetail({
  findingId,
  scanId,
}: {
  findingId: string;
  scanId?: string;
}) {
  const [scanInput, setScanInput] = useState(scanId || "");

  const scan = useQuery({
    queryKey: ["finding-scan", scanId],
    queryFn: () => api.getScan(scanId!, "full"),
    enabled: !!scanId,
    retry: false,
  });

  const findings = useQuery({
    queryKey: ["finding-findings", scanId],
    queryFn: () => api.listFindings(scanId!, "full") as Promise<FindingOut[]>,
    enabled: !!scanId,
    retry: false,
  });

  const report = useQuery({
    queryKey: ["finding-ai", scanId],
    queryFn: () => api.getScanReport(scanId!, "full"),
    enabled: !!scanId,
    retry: false,
  });

  const finding = useMemo(
    () => findings.data?.find((f) => f.id === Number(findingId)),
    [findings.data, findingId],
  );
  const ai = useMemo(() => {
    if (!report.data || !("ai_analyses" in report.data)) return undefined;
    return report.data.ai_analyses.find(
      (a) => a.finding_id === Number(findingId),
    );
  }, [report.data, findingId]);

  const router = useRouter();
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (scanInput.trim()) {
      router.push(
        `/dashboard/findings/${findingId}?scan=${encodeURIComponent(scanInput.trim())}`,
      );
    }
  };

  if (scan.error) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
        {apiError(scan.error)}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <button
          onClick={() => history.back()}
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back
        </button>
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-5 w-5 text-muted-foreground" />
          <h1 className="text-2xl font-bold text-foreground">Finding #{findingId}</h1>
          {finding && (
            <Badge className={`border text-[10px] uppercase ${severityClass(finding.severity)}`}>
              {finding.severity}
            </Badge>
          )}
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          {finding?.title || "Select a scan to load finding details."}
        </p>
      </div>

      {!scanId && (
        <Card className="max-w-md">
          <CardContent className="p-4">
            <form onSubmit={submit} className="space-y-2">
              <Label htmlFor="scan-input">Scan ID</Label>
              <div className="flex gap-2">
                <Input
                  id="scan-input"
                  value={scanInput}
                  onChange={(e) => setScanInput(e.target.value)}
                  placeholder="e.g. 42"
                />
                <Button type="submit" variant="default" size="sm">
                  Load
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Enter the scan ID that produced this finding.
              </p>
            </form>
          </CardContent>
        </Card>
      )}

      {scanId && findings.isLoading && (
        <p className="text-sm text-muted-foreground">Loading findingâ€¦</p>
      )}

      {finding && (
        <>
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge variant="outline">{finding.category}</Badge>
            <Badge variant="outline">conf: {finding.confidence}</Badge>
            <Badge variant="outline">src: {finding.source}</Badge>
            <Badge variant="outline" className="font-mono">
              {finding.fingerprint}
            </Badge>
            {finding.cvss_score != null && (
              <Badge variant="outline" className="font-mono">
                CVSS {finding.cvss_score.toFixed(1)}
              </Badge>
            )}
          </div>

          {finding.description && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Description</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="whitespace-pre-wrap text-sm text-foreground">
                  {finding.description}
                </p>
              </CardContent>
            </Card>
          )}
          {finding.impact && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Impact</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="whitespace-pre-wrap text-sm text-foreground">
                  {finding.impact}
                </p>
              </CardContent>
            </Card>
          )}
          {finding.remediation && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Remediation</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="whitespace-pre-wrap text-sm text-foreground">
                  {finding.remediation}
                </p>
              </CardContent>
            </Card>
          )}
          {finding.evidence && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Evidence</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="overflow-x-auto rounded-md bg-muted p-3 font-mono text-xs text-foreground">
                  {JSON.stringify(finding.evidence, null, 2)}
                </pre>
              </CardContent>
            </Card>
          )}

          {ai && (
            <Card className="border-emerald-200 bg-emerald-500/15/40">
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm text-emerald-800">
                  <BrainCircuit className="h-4 w-4" /> AI analysis
                  <Badge variant="outline" className="ml-auto text-[10px]">
                    {ai.provider}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {ai.summary && (
                  <p className="whitespace-pre-wrap text-emerald-900">{ai.summary}</p>
                )}
                {ai.impact && (
                  <p className="whitespace-pre-wrap text-xs text-emerald-800">
                    <span className="font-medium">Impact: </span>
                    {ai.impact}
                  </p>
                )}
                {ai.remediation && (
                  <p className="whitespace-pre-wrap text-xs text-emerald-800">
                    <span className="font-medium">Remediation: </span>
                    {ai.remediation}
                  </p>
                )}
              </CardContent>
            </Card>
          )}

          {scanId && scan.data && "recon" in scan.data && (
            <div className="flex items-center gap-2 text-sm">
              <ShieldCheck className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">From scan #{scanId}:</span>
              <Link
                href={`/dashboard/scans/${scanId}`}
                className="inline-flex items-center font-medium text-emerald-700 hover:underline"
              >
                {formatUrlPreview(
                  (scan.data.recon as { http?: { url?: string } } | null)
                    ?.http?.url,
                )}
                <ChevronRight className="ml-1 h-4 w-4" />
              </Link>
            </div>
          )}
        </>
      )}

      {scanId && !findings.isLoading && !finding && (
        <p className="text-sm text-muted-foreground">
          Finding not found in scan #{scanId}.
        </p>
      )}
    </div>
  );
}
