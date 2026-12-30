"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { formatDateTime, formatRelative } from "@/lib/format";
import { UserActions } from "@/components/admin/user-actions";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
  StatCard,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminUserDetailPage() {
  const params = useParams<{ id: string }>();
  const userId = params.id;

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-user", userId],
    queryFn: () => api.adminUser(userId),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  return (
    <>
      <Link
        href="/admin/users"
        className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Users
      </Link>

      <AdminPageHeader
        title={data.email}
        subtitle={`${data.name || "No name"} · joined ${formatDateTime(data.created_at)}`}
      />

      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard label="Role" value={data.role} />
        <StatCard label="Status" value={data.status} />
        <StatCard label="Projects / Scans" value={`${data.projects_count} / ${data.scans_count}`} />
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Account actions</CardTitle>
        </CardHeader>
        <CardContent>
          <UserActions userId={data.id} role={data.role} status={data.status} />
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Projects ({data.projects.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {data.projects.length === 0 && <EmptyNote>No projects.</EmptyNote>}
            {data.projects.map((p) => (
              <Link
                key={p.id}
                href={`/admin/projects/${p.id}`}
                className="flex items-center justify-between gap-2 rounded-md border border-border px-3 py-2 text-sm hover:bg-muted"
              >
                <span className="truncate font-medium text-foreground">{p.name}</span>
                <span className="shrink-0 text-xs text-muted-foreground">
                  {formatRelative(p.created_at)}
                </span>
              </Link>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Recent scans</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {data.scans.length === 0 && <EmptyNote>No scans.</EmptyNote>}
            {data.scans.map((s) => (
              <Link
                key={s.id}
                href={`/admin/scans/${s.id}`}
                className="flex items-center justify-between gap-2 rounded-md border border-border px-3 py-2 text-sm hover:bg-muted"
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
              </Link>
            ))}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
