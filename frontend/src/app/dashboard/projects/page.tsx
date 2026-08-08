"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowRight, FolderKanban, Globe } from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { formatUrlPreview, scoreColor } from "@/lib/format";

export default function ProjectsPage() {
  const { data: scans, isLoading } = useQuery({
    queryKey: ["projects-scans"],
    queryFn: () => api.listScans(50, "me"),
  });

  const targets = new Map<string, { url: string; score: number | null; id: number }>();
  for (const s of scans || []) {
    const url = s.recon_teaser?.url;
    if (!url) continue;
    const host = formatUrlPreview(url);
    if (!targets.has(host)) {
      targets.set(host, { url, score: s.security_score, id: s.target_id });
    }
  }

  const items = [...targets.entries()];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Projects</h1>
        <p className="text-sm text-muted-foreground">
          Groups of targets you have scanned with AegisScan.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {isLoading &&
          Array.from({ length: 6 }).map((_, i) => (
            <Card key={i}>
              <CardContent className="p-4">
                <div className="h-4 w-24 animate-pulse rounded bg-muted" />
                <div className="mt-3 h-3 w-16 animate-pulse rounded bg-muted" />
              </CardContent>
            </Card>
          ))}

        {!isLoading && items.length === 0 && (
          <Card className="sm:col-span-2 lg:col-span-3">
            <CardContent className="flex flex-col items-center gap-3 p-8 text-center">
              <FolderKanban className="h-10 w-10 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">
                No targets yet. Run your first scan to see it here.
              </p>
              <Link
                href="/dashboard"
                className="inline-flex items-center text-sm font-medium text-emerald-700 hover:underline"
              >
                Start a scan <ArrowRight className="ml-1 h-4 w-4" />
              </Link>
            </CardContent>
          </Card>
        )}

        {items.map(([host, t]) => (
          <Link key={host} href={`/dashboard/targets/${t.id}`}>
            <Card className="h-full border-border transition-colors hover:border-emerald-300">
              <CardContent className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-2 text-sm font-semibold text-foreground">
                    <Globe className="h-4 w-4 text-muted-foreground" />
                    {host}
                  </span>
                  {t.score != null && (
                    <Badge
                      variant="outline"
                      className="font-mono text-xs"
                      style={{ color: scoreColor(t.score) }}
                    >
                      {t.score}
                    </Badge>
                  )}
                </div>
                <p className="mt-1 truncate text-xs text-muted-foreground">{t.url}</p>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
