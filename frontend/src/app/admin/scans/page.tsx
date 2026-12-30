"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const SCAN_STATUSES = [
  "QUEUED",
  "INITIALIZING",
  "RECON",
  "SCANNING",
  "ANALYZING",
  "GENERATING_REPORT",
  "COMPLETED",
  "COMPLETED_WITH_WARNINGS",
  "FAILED",
  "CANCELLED",
];

export default function AdminScansPage() {
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-scans", status, search],
    queryFn: () =>
      api.adminScans({
        status: status === "all" ? undefined : status,
        search: search.trim() || undefined,
      }),
  });

  return (
    <>
      <AdminPageHeader
        title="Scan monitoring"
        subtitle="All scans across the platform. Open a scan for live progress and cancellation."
      />

      <div className="flex flex-wrap items-center gap-2">
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search target or owner email"
          className="h-9 max-w-xs text-sm"
        />
        <Select value={status} onValueChange={(v) => setStatus(v ?? "all")}>
          <SelectTrigger className="h-9 w-44 text-xs data-[size=default]:h-9">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {SCAN_STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {isLoading && <LoadingNote />}
      {error && <ErrorNote error={error} />}

      {data && (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2 font-medium">Scan</th>
                    <th className="px-4 py-2 font-medium">Target</th>
                    <th className="px-4 py-2 font-medium">Owner</th>
                    <th className="px-4 py-2 font-medium">Profile</th>
                    <th className="px-4 py-2 font-medium">Status</th>
                    <th className="px-4 py-2 font-medium">Score</th>
                    <th className="px-4 py-2 font-medium">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((s) => (
                    <tr key={s.id} className="border-b border-border last:border-0">
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/admin/scans/${s.id}`}
                          className="font-medium text-foreground hover:underline"
                        >
                          {s.id}
                        </Link>
                      </td>
                      <td className="max-w-xs truncate px-4 py-2.5 text-xs text-foreground">
                        {s.target_url}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {s.owner_email || (s.anonymous ? "anonymous" : "—")}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {s.profile}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant="outline" className="text-[10px]">
                          {s.status}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5 text-xs font-semibold text-foreground">
                        {s.security_score ?? "—"}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {formatDateTime(s.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {data.items.length === 0 && (
              <div className="px-4">
                <EmptyNote>No scans match the filters.</EmptyNote>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </>
  );
}
