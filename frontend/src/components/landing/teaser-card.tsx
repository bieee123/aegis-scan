"use client";

import Link from "next/link";
import { ArrowRight, Gauge, Server } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { FindingPreview, ScanPreview } from "@/lib/types";
import { formatUrlPreview, scoreColor, severityClass } from "@/lib/format";

export function TeaserCard({
  scan,
  findings,
}: {
  scan: ScanPreview;
  findings: FindingPreview[];
}) {
  const score = scan.security_score;
  const teaser = scan.recon_teaser;
  const color = scoreColor(score);

  return (
    <Card className="w-full border-border shadow-sm">
      <CardContent className="space-y-4 p-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-wide text-muted-foreground">
              Preview results
            </p>
            <p className="mt-0.5 text-sm font-semibold text-foreground">
              {formatUrlPreview(teaser?.url || scan.recon_teaser?.final_url)}
            </p>
          </div>
          <div className="flex items-center gap-3">
            {score != null && (
              <div className="flex flex-col items-center">
                <span
                  className="text-2xl font-bold"
                  style={{ color }}
                >
                  {score}
                </span>
                <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
                  score
                </span>
              </div>
            )}
            <Badge variant="outline" className="font-mono text-xs">
              {scan.profile} scan
            </Badge>
          </div>
        </div>

        {(teaser?.server || teaser?.status_code != null) && (
          <div className="flex flex-wrap items-center gap-3 rounded-lg bg-muted p-3 text-xs text-muted-foreground">
            {teaser?.status_code != null && (
              <span className="inline-flex items-center gap-1">
                <Gauge className="h-3.5 w-3.5" />
                HTTP {teaser.status_code}
              </span>
            )}
            {teaser?.server && (
              <span className="inline-flex items-center gap-1">
                <Server className="h-3.5 w-3.5" />
                {teaser.server}
              </span>
            )}
            {teaser?.response_time_ms != null && (
              <span className="inline-flex items-center gap-1">
                {teaser.response_time_ms}ms
              </span>
            )}
            {teaser?.title && (
              <span className="truncate italic text-muted-foreground">
                â€œ{teaser.title}â€
              </span>
            )}
          </div>
        )}

        {teaser?.technologies && teaser.technologies.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {teaser.technologies.slice(0, 12).map((t) => (
              <Badge key={t} variant="secondary" className="text-[11px]">
                {t}
              </Badge>
            ))}
            {teaser.technologies.length > 12 && (
              <span className="text-[11px] text-muted-foreground">
                +{teaser.technologies.length - 12} more
              </span>
            )}
          </div>
        )}

        {findings.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-xs font-medium text-foreground">
              {findings.length} finding{findings.length === 1 ? "" : "s"} detected
            </p>
            {findings.slice(0, 4).map((f) => (
              <div
                key={f.id}
                className="flex items-center justify-between gap-3 rounded-md border border-border bg-card px-3 py-2"
              >
                <span className="truncate text-xs font-medium text-foreground">
                  {f.title}
                </span>
                <Badge
                  className={`shrink-0 border text-[10px] uppercase ${severityClass(f.severity)}`}
                >
                  {f.severity}
                </Badge>
              </div>
            ))}
          </div>
        )}

        <Button
          className="w-full"
          render={<Link href={`/register?next=/dashboard/scans/${scan.id}`} />}
        >
          Create a free account to see full results
          <ArrowRight className="ml-2 h-4 w-4" />
        </Button>
        <p className="text-center text-[11px] text-muted-foreground">
          Or{" "}
          <Link
            href={`/login?next=/dashboard/scans/${scan.id}`}
            className="underline underline-offset-2 hover:text-foreground"
          >
            sign in
          </Link>{" "}
          to claim this scan.
        </p>
      </CardContent>
    </Card>
  );
}
