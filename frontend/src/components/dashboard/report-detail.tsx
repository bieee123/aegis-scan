"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import {
  ArrowLeft,
  Download,
  FileJson,
  FileText,
  ShieldCheck,
} from "lucide-react";
import { api, apiError, downloadBlob } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { formatDateTime, formatUrlPreview, scoreColor } from "@/lib/format";

export function ReportDetail({ scanId }: { scanId: string }) {
  const [downloading, setDownloading] = useState<string | null>(null);

  const scan = useQuery({
    queryKey: ["report-scan", scanId],
    queryFn: () => api.getScan(scanId, "preview"),
    retry: false,
  });

  const download = async (format: "json" | "web" | "pdf") => {
    setDownloading(format);
    try {
      const blob = await api.downloadReport(scanId, format);
      downloadBlob(
        blob,
        `aegisscan-report-${scanId}.${format === "pdf" ? "pdf" : format === "json" ? "json" : "html"}`,
      );
    } catch (err) {
      console.error(err);
    } finally {
      setDownloading(null);
    }
  };

  if (scan.error) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
        {apiError(scan.error)}
      </div>
    );
  }

  const s = scan.data;

  return (
    <div className="space-y-6">
      <div>
        <Link
          href={`/dashboard/scans/${scanId}`}
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Scan #{scanId}
        </Link>
        <div className="flex items-center gap-2">
          <FileText className="h-5 w-5 text-muted-foreground" />
          <h1 className="text-2xl font-bold text-foreground">Reports</h1>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Download the scan report in your preferred format.
        </p>
      </div>

      <Card>
        <CardContent className="space-y-3 p-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-2">
              <ShieldCheck className="h-4 w-4 shrink-0 text-muted-foreground" />
              <span className="truncate text-sm font-medium text-foreground">
                {formatUrlPreview(
                  s && "recon_teaser" in s ? s.recon_teaser?.url : undefined,
                )}
              </span>
            </div>
            {s?.security_score != null && (
              <span
                className="shrink-0 text-lg font-bold"
                style={{ color: scoreColor(s.security_score) }}
              >
                {s.security_score}
              </span>
            )}
          </div>
          <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
            <Badge variant="outline">{s?.profile}</Badge>
            <Badge variant="outline">{s?.status}</Badge>
            {s?.completed_at && (
              <span>{formatDateTime(s.completed_at)}</span>
            )}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="flex flex-col items-center gap-2 p-5 text-center">
            <FileText className="h-8 w-8 text-emerald-500" />
            <div>
              <p className="font-medium text-foreground">Web report</p>
              <p className="text-xs text-muted-foreground">Interactive HTML view</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => download("web")}
              disabled={downloading === "web"}
            >
              <Download className="mr-1.5 h-4 w-4" />
              {downloading === "web" ? "Downloadingâ€¦" : "Download"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col items-center gap-2 p-5 text-center">
            <Download className="h-8 w-8 text-red-600" />
            <div>
              <p className="font-medium text-foreground">PDF report</p>
              <p className="text-xs text-muted-foreground">Shareable PDF document</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => download("pdf")}
              disabled={downloading === "pdf"}
            >
              <Download className="mr-1.5 h-4 w-4" />
              {downloading === "pdf" ? "Downloadingâ€¦" : "Download"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col items-center gap-2 p-5 text-center">
            <FileJson className="h-8 w-8 text-muted-foreground" />
            <div>
              <p className="font-medium text-foreground">JSON report</p>
              <p className="text-xs text-muted-foreground">Machine-readable data</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => download("json")}
              disabled={downloading === "json"}
            >
              <Download className="mr-1.5 h-4 w-4" />
              {downloading === "json" ? "Downloadingâ€¦" : "Download"}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
