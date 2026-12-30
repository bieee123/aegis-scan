"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { formatDateTime, formatRelative } from "@/lib/format";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminProjectDetailPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-project", projectId],
    queryFn: () => api.adminProject(projectId),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  return (
    <>
      <Link
        href="/admin/projects"
        className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Projects
      </Link>

      <AdminPageHeader
        title={data.name}
        subtitle={`Owner: ${data.owner_email || (data.owner_id ? `user #${data.owner_id}` : "anonymous")} · created ${formatDateTime(data.created_at)}`}
      />

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Targets ({data.targets.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-1.5">
          {data.targets.length === 0 && <EmptyNote>No targets.</EmptyNote>}
          {data.targets.map((t) => (
            <div
              key={t.id}
              className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2 text-sm"
            >
              <span className="min-w-0 flex-1 truncate text-foreground">{t.url}</span>
              <Badge
                className={`shrink-0 border text-[10px] ${
                  t.authorization_confirmed
                    ? "bg-emerald-100 text-emerald-700"
                    : "bg-amber-100 text-amber-700"
                }`}
              >
                {t.authorization_confirmed ? "authorized" : "not authorized"}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Scans ({data.scans.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-1.5">
          {data.scans.length === 0 && <EmptyNote>No scans.</EmptyNote>}
          {data.scans.map((s) => (
            <Link
              key={s.id}
              href={`/admin/scans/${s.id}`}
              className="flex items-center justify-between gap-3 rounded-md border border-border px-3 py-2 text-sm hover:bg-muted"
            >
              <span className="min-w-0 flex-1 truncate text-foreground">
                {s.target_url}
              </span>
              <Badge variant="outline" className="shrink-0 text-[10px]">
                {s.status}
              </Badge>
              {s.security_score != null && (
                <span className="shrink-0 text-xs font-semibold text-muted-foreground">
                  {s.security_score}
                </span>
              )}
              <span className="shrink-0 text-xs text-muted-foreground">
                {formatRelative(s.created_at)}
              </span>
            </Link>
          ))}
        </CardContent>
      </Card>
    </>
  );
}
