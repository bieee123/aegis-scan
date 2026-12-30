"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  AdminPageHeader,
  EmptyNote,
  ErrorNote,
  LoadingNote,
  StatCard,
} from "@/components/admin/ui";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export default function AdminAiProvidersPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-ai-providers"],
    queryFn: () => api.adminAiProviders(),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;
  if (!data) return null;

  return (
    <>
      <AdminPageHeader
        title="AI provider health"
        subtitle="Usage, success rate, rate-limit hits and fallback rate across all scans."
      />

      <div className="grid gap-3 sm:grid-cols-4">
        <StatCard label="Total requests" value={data.totals.requests} />
        <StatCard label="Successes" value={data.totals.successes} />
        <StatCard label="Failures" value={data.totals.failures} />
        <StatCard
          label="Fallback to rule-based"
          value={`${data.fallback_rate}%`}
          hint="Share of requests handled by the deterministic rule engine"
        />
      </div>

      <Card>
        <CardContent className="p-0">
          {data.providers.length === 0 ? (
            <div className="px-4">
              <EmptyNote>No provider usage recorded yet.</EmptyNote>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2 font-medium">Provider</th>
                    <th className="px-4 py-2 font-medium">Requests</th>
                    <th className="px-4 py-2 font-medium">Success rate</th>
                    <th className="px-4 py-2 font-medium">Failures</th>
                    <th className="px-4 py-2 font-medium">Rate limits</th>
                    <th className="px-4 py-2 font-medium">Tokens</th>
                    <th className="px-4 py-2 font-medium">Health</th>
                  </tr>
                </thead>
                <tbody>
                  {data.providers.map((p) => (
                    <tr key={p.provider} className="border-b border-border last:border-0">
                      <td className="px-4 py-2.5 font-medium text-foreground">
                        {p.provider}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.requests}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.success_rate}%
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.failures}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.rate_limit_hits}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-muted-foreground">
                        {p.tokens_used}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          className={`border text-[10px] ${
                            p.alert
                              ? "bg-red-100 text-red-700"
                              : "bg-emerald-100 text-emerald-700"
                          }`}
                        >
                          {p.alert ? "failing" : "ok"}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </>
  );
}
