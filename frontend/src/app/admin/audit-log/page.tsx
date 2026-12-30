"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
} from "@/components/admin/ui";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function AdminAuditLogPage() {
  const [action, setAction] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-audit-logs", action],
    queryFn: () =>
      api.adminAuditLogs({ action: action.trim() || undefined }),
  });

  return (
    <>
      <AdminPageHeader
        title="Audit log"
        subtitle="Every admin action is recorded: who did what, to which target, and when."
      />

      <Input
        value={action}
        onChange={(e) => setAction(e.target.value)}
        placeholder="Filter by action (e.g. user.update, scan.cancel)"
        className="h-9 max-w-sm text-sm"
      />

      {isLoading && <LoadingNote />}
      {error && <ErrorNote error={error} />}

      {data && (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2 font-medium">When</th>
                    <th className="px-4 py-2 font-medium">Admin</th>
                    <th className="px-4 py-2 font-medium">Action</th>
                    <th className="px-4 py-2 font-medium">Target</th>
                    <th className="px-4 py-2 font-medium">Details</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((log) => (
                    <tr key={log.id} className="border-b border-border last:border-0">
                      <td className="whitespace-nowrap px-4 py-2.5 text-xs text-muted-foreground">
                        {formatDateTime(log.created_at)}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-foreground">
                        {log.admin_email || log.admin_user_id}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-foreground">
                        {log.action}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {log.target_type ? `${log.target_type} #${log.target_id ?? ""}` : "—"}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[11px] text-muted-foreground">
                        {log.metadata ? JSON.stringify(log.metadata) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {data.items.length === 0 && (
              <div className="px-4">
                <EmptyNote>No audit entries match the filter.</EmptyNote>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </>
  );
}
