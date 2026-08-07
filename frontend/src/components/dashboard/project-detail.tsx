"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowLeft, ArrowRight, FolderKanban, Globe } from "lucide-react";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatRelative, formatUrlPreview, scoreColor } from "@/lib/format";

export function ProjectDetail({ projectId }: { projectId: string }) {
  const { data: scans } = useQuery({
    queryKey: ["project-scans", projectId],
    queryFn: () => api.listScans(50),
  });

  return (
    <div className="space-y-6">
      <div>
        <Link
          href="/dashboard/projects"
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Projects
        </Link>
        <div className="flex items-center gap-2">
          <FolderKanban className="h-5 w-5 text-slate-400" />
          <h1 className="text-2xl font-bold text-slate-900">
            Project #{projectId}
          </h1>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Targets and scans associated with this project.
        </p>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Scans</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {scans?.map((s) => (
            <Link
              key={s.id}
              href={`/dashboard/scans/${s.id}`}
              className="flex items-center justify-between gap-3 rounded-md border border-slate-100 px-3 py-2 hover:bg-slate-50"
            >
              <div className="flex min-w-0 items-center gap-2">
                <Globe className="h-4 w-4 shrink-0 text-slate-400" />
                <span className="truncate text-sm text-slate-800">
                  {formatUrlPreview(s.recon_teaser?.url)}
                </span>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {s.security_score != null && (
                  <span
                    className="text-sm font-semibold"
                    style={{ color: scoreColor(s.security_score) }}
                  >
                    {s.security_score}
                  </span>
                )}
                <span className="text-xs text-slate-500">
                  {formatRelative(s.created_at)}
                </span>
                <ArrowRight className="h-4 w-4 text-slate-400" />
              </div>
            </Link>
          ))}
          {scans && scans.length === 0 && (
            <p className="text-sm text-slate-500">
              No scans recorded for this project.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
