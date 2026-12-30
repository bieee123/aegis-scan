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
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function AdminProjectsPage() {
  const [search, setSearch] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-projects", search],
    queryFn: () => api.adminProjects({ search: search.trim() || undefined }),
  });

  return (
    <>
      <AdminPageHeader
        title="Projects & targets"
        subtitle="All projects across users — useful for investigating abuse reports."
      />

      <Input
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search project or owner"
        className="h-9 max-w-xs text-sm"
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
                    <th className="px-4 py-2 font-medium">Project</th>
                    <th className="px-4 py-2 font-medium">Owner</th>
                    <th className="px-4 py-2 font-medium">Targets</th>
                    <th className="px-4 py-2 font-medium">Scans</th>
                    <th className="px-4 py-2 font-medium">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((p) => (
                    <tr key={p.id} className="border-b border-border last:border-0">
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/admin/projects/${p.id}`}
                          className="font-medium text-foreground hover:underline"
                        >
                          {p.name}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.owner_email || (p.owner_id ? `user #${p.owner_id}` : "anonymous")}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.targets_count}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.scans_count}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {formatDateTime(p.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {data.items.length === 0 && (
              <div className="px-4">
                <EmptyNote>No projects match the search.</EmptyNote>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </>
  );
}
