"use client";

import { useQuery } from "@tanstack/react-query";
import { BrainCircuit, Cpu } from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export default function AiSettingsPage() {
  const config = useQuery({
    queryKey: ["ai-config"],
    queryFn: () => api.aiConfig(),
  });
  const usage = useQuery({
    queryKey: ["ai-usage"],
    queryFn: () => api.aiUsage(),
    retry: false,
  });

  const c = config.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
          <BrainCircuit className="h-6 w-6" /> AI Settings
        </h1>
        <p className="text-sm text-slate-600">
          Configuration and usage of the AI analysis layer.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Cpu className="h-4 w-4" /> Configuration
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {c ? (
              <>
                <ConfigRow label="Enabled" value={c.enabled ? "yes" : "no"} />
                <ConfigRow label="Provider order" value={c.provider_order.join(", ") || "—"} />
                <ConfigRow label="Max retries" value={c.max_retries} />
                <ConfigRow label="Timeout (s)" value={c.timeout_seconds} />
                <ConfigRow label="Max tokens" value={c.max_tokens} />
                <ConfigRow label="Prompt versions" value={c.prompt_versions} />
              </>
            ) : (
              <div className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-2/3" />
                <Skeleton className="h-4 w-1/2" />
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Provider usage</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {usage.isLoading && <Skeleton className="h-20 w-full" />}
            {usage.error && (
              <p className="text-sm text-slate-500">No usage data available.</p>
            )}
            {usage.data?.map((u) => (
              <div
                key={`${u.provider}-${u.date}`}
                className="flex items-center justify-between rounded-md border border-slate-100 px-3 py-2 text-sm"
              >
                <div className="min-w-0">
                  <p className="font-medium text-slate-800">{u.provider}</p>
                  <p className="text-xs text-slate-500">
                    {u.date} · {u.model || "default"}
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <Badge variant="outline" className="text-[10px]">
                    {u.requests} req
                  </Badge>
                  <Badge variant="outline" className="text-[10px]">
                    {u.tokens_used} tok
                  </Badge>
                  {u.failures > 0 && (
                    <Badge className="bg-red-100 text-red-700 text-[10px]">
                      {u.failures} fail
                    </Badge>
                  )}
                </div>
              </div>
            ))}
            {usage.data && usage.data.length === 0 && (
              <p className="text-sm text-slate-500">No usage recorded yet.</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function ConfigRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-slate-800">{value}</span>
    </div>
  );
}
