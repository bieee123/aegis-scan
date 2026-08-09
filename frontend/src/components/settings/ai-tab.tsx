"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Cpu,
  KeyRound,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, apiError } from "@/lib/api";
import { formatUrlPreview } from "@/lib/format";
import type {
  ByokProviderModels,
  FreeModelOption,
  ProviderUsageOut,
  ScanPreview,
} from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";

const PROVIDER_LABELS: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  openrouter: "OpenRouter",
  groq: "Groq",
  ollama: "Ollama",
};

function providerLabel(provider: string): string {
  return PROVIDER_LABELS[provider] ?? provider;
}

const MODES = [
  {
    label: "AI ENHANCED",
    badge: "bg-violet-100 text-violet-700",
    body: "An AI provider is enabled and reachable. Findings are analyzed by the LLM, with summary, impact and remediation generated per finding.",
  },
  {
    label: "RULE-BASED",
    badge: "bg-muted text-muted-foreground",
    body: "The AI provider is enabled but unreachable or failing, so AegisScan fell back to deterministic rules for prioritization. No LLM analysis is written.",
  },
  {
    label: "AI UNAVAILABLE",
    badge: "bg-amber-100 text-amber-700",
    body: "AI is disabled in the configuration. Scans run on rules and heuristics only; no analysis or summaries are produced.",
  },
];

const MODE_BADGE: Record<string, string> = {
  "AI ENHANCED": "bg-violet-100 text-violet-700",
  "RULE-BASED": "bg-muted text-muted-foreground",
  "AI UNAVAILABLE": "bg-amber-100 text-amber-700",
};

type ProviderAgg = {
  provider: string;
  model: string | null;
  requests: number;
  successes: number;
  failures: number;
  rate_limit_hits: number;
  tokens_used: number;
};

function aggregateByProvider(usage: ProviderUsageOut[] | undefined): ProviderAgg[] {
  const map = new Map<string, ProviderAgg>();
  for (const u of usage ?? []) {
    const agg = map.get(u.provider) ?? {
      provider: u.provider,
      model: u.model,
      requests: 0,
      successes: 0,
      failures: 0,
      rate_limit_hits: 0,
      tokens_used: 0,
    };
    agg.requests += u.requests;
    agg.successes += u.successes;
    agg.failures += u.failures;
    agg.rate_limit_hits += u.rate_limit_hits;
    agg.tokens_used += u.tokens_used;
    map.set(u.provider, agg);
  }
  return [...map.values()];
}

function usageByDay(usage: ProviderUsageOut[] | undefined) {
  const map = new Map<string, { requests: number; failures: number; tokens_used: number }>();
  for (const u of usage ?? []) {
    const agg = map.get(u.date) ?? { requests: 0, failures: 0, tokens_used: 0 };
    agg.requests += u.requests;
    agg.failures += u.failures;
    agg.tokens_used += u.tokens_used;
    map.set(u.date, agg);
  }
  return [...map.entries()]
    .map(([date, v]) => ({ date, ...v }))
    .sort((a, b) => a.date.localeCompare(b.date));
}

function providerHealth(agg: ProviderAgg) {
  if (agg.requests === 0) return { label: "No usage yet", className: "bg-muted text-muted-foreground" };
  if (agg.failures === 0 && agg.rate_limit_hits === 0) {
    return { label: "Healthy", className: "bg-emerald-100 text-emerald-700" };
  }
  return { label: "Degraded", className: "bg-amber-100 text-amber-700" };
}

type ProviderRow = ProviderAgg & {
  source: "free" | "byok" | "both" | "usage";
  active: boolean;
  freeModel?: string;
  byokModels: string[];
};

function emptyRow(provider: string, source: ProviderRow["source"]): ProviderRow {
  return {
    provider,
    source,
    active: false,
    freeModel: undefined,
    byokModels: [],
    model: null,
    requests: 0,
    successes: 0,
    failures: 0,
    rate_limit_hits: 0,
    tokens_used: 0,
  };
}

function buildProviderRows(opts: {
  free: FreeModelOption[];
  byok: ByokProviderModels[];
  usage: ProviderAgg[];
  providerOrder: string[];
  myKeys: string[];
}): ProviderRow[] {
  const map = new Map<string, ProviderRow>();
  const myKeysSet = new Set(opts.myKeys);

  for (const f of opts.free) {
    map.set(f.provider, { ...emptyRow(f.provider, "free"), freeModel: f.model });
  }
  // BYOK providers appear only when the user has saved a key for them —
  // the curated catalog is not shown by default.
  for (const b of opts.byok) {
    if (!myKeysSet.has(b.provider)) continue;
    const existing = map.get(b.provider);
    if (existing) {
      existing.source = "both";
      existing.byokModels = b.models;
    } else {
      map.set(b.provider, { ...emptyRow(b.provider, "byok"), byokModels: b.models });
    }
  }
  for (const u of opts.usage) {
    const existing = map.get(u.provider);
    if (existing) {
      Object.assign(existing, {
        model: u.model,
        requests: u.requests,
        successes: u.successes,
        failures: u.failures,
        rate_limit_hits: u.rate_limit_hits,
        tokens_used: u.tokens_used,
      });
    } else {
      map.set(u.provider, { ...emptyRow(u.provider, "usage"), ...u });
    }
  }

  // The active provider is the first configured (free) provider in the
  // fallback chain — the one the scanner will try first by default.
  const freeSet = new Set(opts.free.map((f) => f.provider));
  const active = opts.providerOrder.find((p) => freeSet.has(p));
  if (active) {
    const row = map.get(active);
    if (row) row.active = true;
  }

  const orderIndex = (p: string) => {
    const i = opts.providerOrder.indexOf(p);
    return i === -1 ? opts.providerOrder.length : i;
  };
  const rank = (r: ProviderRow) =>
    r.source === "free" || r.source === "both" ? 0 : r.source === "byok" ? 1 : 2;

  return [...map.values()].sort((a, b) => {
    if (a.active !== b.active) return a.active ? -1 : 1;
    if (rank(a) !== rank(b)) return rank(a) - rank(b);
    return orderIndex(a.provider) - orderIndex(b.provider);
  });
}

export function AiTab() {
  const queryClient = useQueryClient();
  const config = useQuery({
    queryKey: ["ai-config"],
    queryFn: () => api.aiConfig(),
  });
  const catalog = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => api.aiModelCatalog(),
  });
  const usage = useQuery({
    queryKey: ["ai-usage"],
    queryFn: () => api.aiUsage(),
    retry: false,
  });
  const scans = useQuery({
    queryKey: ["ai-scans"],
    queryFn: () => api.listScans(100, "me"),
    retry: false,
  });
  const myKeys = useQuery({
    queryKey: ["ai-my-keys"],
    queryFn: () => api.listMyKeys(),
    retry: false,
  });

  const [newProvider, setNewProvider] = useState<string>("");
  const [newKey, setNewKey] = useState<string>("");
  const [keyError, setKeyError] = useState<string | null>(null);

  const saveKey = useMutation({
    mutationFn: ({ provider, apiKey }: { provider: string; apiKey: string }) =>
      api.saveMyKey(provider, apiKey),
    onSuccess: (providers) => {
      queryClient.setQueryData(["ai-my-keys"], providers);
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
      setNewKey("");
      setNewProvider("");
      setKeyError(null);
    },
    onError: (err) => setKeyError(apiError(err)),
  });
  const deleteKey = useMutation({
    mutationFn: (provider: string) => api.deleteMyKey(provider),
    onSuccess: (providers) => {
      queryClient.setQueryData(["ai-my-keys"], providers);
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
    },
    onError: (err) => setKeyError(apiError(err)),
  });

  const c = config.data;
  const providers = aggregateByProvider(usage.data);
  const chartData = usageByDay(usage.data);
  const providerRows = buildProviderRows({
    free: catalog.data?.free ?? [],
    byok: catalog.data?.byok ?? [],
    usage: providers,
    providerOrder: c?.provider_order ?? [],
    myKeys: myKeys.data ?? [],
  });
  const aiScans: ScanPreview[] = (scans.data ?? [])
    .filter((s) => s.ai_mode)
    .slice(0, 8);
  const savedKeys = myKeys.data ?? [];
  const byokProviders = catalog.data?.byok ?? [];
  const selectedProvider = newProvider;

  const handleSaveKey = (e: React.FormEvent) => {
    e.preventDefault();
    const provider = selectedProvider;
    if (!provider || !newKey.trim()) return;
    saveKey.mutate({ provider, apiKey: newKey.trim() });
  };

  return (
    <div className="space-y-4">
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
                <ConfigRow
                  label="Provider order"
                  value={
                    c.provider_order.length > 0
                      ? c.provider_order.map((p) => (
                          <Badge key={p} variant="outline" className="text-xs">
                            {p}
                          </Badge>
                        ))
                      : "—"
                  }
                />
                <ConfigRow label="Max retries" value={c.max_retries} />
                <ConfigRow label="Timeout (s)" value={c.timeout_seconds} />
                <ConfigRow label="Max tokens" value={c.max_tokens} />
                <ConfigRow
                  label="Prompt versions"
                  value={
                    c.prompt_versions
                      ? (c.prompt_versions.split(",").filter((v) => v.trim()).map((v) => (
                          <Badge key={v} variant="outline" className="text-xs">
                            {v.trim()}
                          </Badge>
                        )))
                      : "—"
                  }
                />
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
            <CardTitle className="flex items-center gap-2 text-sm">
              <Activity className="h-4 w-4" /> Provider status
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(usage.isLoading || catalog.isLoading) && (
              <Skeleton className="h-20 w-full" />
            )}
            {usage.error && (
              <p className="text-sm text-muted-foreground">No usage data available.</p>
            )}
            {providerRows.map((p) => {
              const health = providerHealth(p);
              const subtitle = [
                p.source !== "usage" && p.freeModel
                  ? `Free · ${p.freeModel}`
                  : null,
                p.byokModels.length > 0
                  ? `Your key · ${p.byokModels.slice(0, 2).join(", ")}${p.byokModels.length > 2 ? "…" : ""}`
                  : null,
                p.requests > 0
                  ? `${p.successes}/${p.requests} ok · ${p.tokens_used} tok`
                  : null,
              ]
                .filter(Boolean)
                .join(" · ");
              return (
                <div
                  key={p.provider}
                  className={`flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm ${
                    p.active ? "bg-violet-50/60 ring-1 ring-violet-200 dark:bg-violet-500/10" : ""
                  }`}
                >
                  <div className="min-w-0">
                    <p className="flex items-center gap-1.5 font-medium text-foreground">
                      {providerLabel(p.provider)}
                      {p.active && (
                        <Badge className="bg-violet-100 text-violet-700 text-[10px]">
                          Active
                        </Badge>
                      )}
                      {p.source === "free" && (
                        <Badge variant="outline" className="text-[10px]">
                          Free
                        </Badge>
                      )}
                      {p.source === "byok" && (
                        <Badge variant="outline" className="text-[10px]">
                          Your key
                        </Badge>
                      )}
                    </p>
                    {subtitle && (
                      <p className="truncate text-xs text-muted-foreground">{subtitle}</p>
                    )}
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {p.failures > 0 && (
                      <Badge className="bg-red-100 text-red-700 text-[10px]">
                        {p.failures} fail
                      </Badge>
                    )}
                    {p.rate_limit_hits > 0 && (
                      <Badge className="bg-orange-100 text-orange-700 text-[10px]">
                        {p.rate_limit_hits} limited
                      </Badge>
                    )}
                    <Badge className={`text-[10px] ${health.className}`}>
                      {health.label}
                    </Badge>
                  </div>
                </div>
              );
            })}
            {!usage.isLoading && !catalog.isLoading && providerRows.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No providers configured yet.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <KeyRound className="h-4 w-4" /> Your API keys
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Bring your own key to unlock the BYOK models for a provider. Keys are
            encrypted at rest, used only for your scans, and never shown again
            once saved.
          </p>

          <form
            onSubmit={handleSaveKey}
            className="flex flex-col gap-2 sm:grid sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] sm:items-end"
          >
            <div className="flex flex-col gap-1">
              <span className="text-xs text-muted-foreground">Provider</span>
              <Select
                value={selectedProvider}
                onValueChange={(v) => setNewProvider(v ?? "")}
              >
                <SelectTrigger className="h-9 w-full data-[size=default]:h-9">
                  <SelectValue placeholder="Select provider" />
                </SelectTrigger>
                <SelectContent>
                  {byokProviders.map((p) => (
                    <SelectItem key={p.provider} value={p.provider}>
                      {providerLabel(p.provider)}
                      {savedKeys.includes(p.provider) ? " · saved" : ""}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-1">
              <span className="text-xs text-muted-foreground">API key</span>
              <Input
                type="password"
                value={newKey}
                onChange={(e) => {
                  setNewKey(e.target.value);
                  if (keyError) setKeyError(null);
                }}
                placeholder="sk-…"
                autoComplete="new-password"
                data-1p-ignore
                data-lpignore="true"
                className="h-9 w-full text-sm"
              />
            </div>
            <Button
              type="submit"
              disabled={!selectedProvider || !newKey.trim() || saveKey.isPending}
              className="h-9 shrink-0"
            >
              {saveKey.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <KeyRound className="h-4 w-4" />
              )}
              Save key
            </Button>
          </form>

          {keyError && <p className="text-xs text-destructive">{keyError}</p>}
          {(saveKey.error || deleteKey.error) && !keyError && (
            <p className="text-xs text-destructive">
              {apiError(saveKey.error ?? deleteKey.error)}
            </p>
          )}

          <div className="space-y-1">
            {myKeys.isLoading && <Skeleton className="h-10 w-full" />}
            {!myKeys.isLoading && savedKeys.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No keys saved yet. Only free-tier providers are shown until you
                add your own key.
              </p>
            )}
            {savedKeys.map((p) => (
              <div
                key={p}
                className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm"
              >
                <span className="font-medium text-foreground">
                  {providerLabel(p)}
                  <Badge variant="outline" className="ml-2 text-[10px]">
                    Your key
                  </Badge>
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="text-destructive hover:bg-red-50 dark:hover:bg-red-500/10"
                  disabled={deleteKey.isPending}
                  onClick={() => deleteKey.mutate(p)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </Button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <BrainCircuit className="h-4 w-4" /> Usage over time
          </CardTitle>
        </CardHeader>
        <CardContent>
          {usage.isLoading && <Skeleton className="h-40 w-full" />}
          {usage.error && (
            <p className="text-sm text-muted-foreground">No usage data available.</p>
          )}
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: -16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickLine={false} axisLine={{ stroke: "#e2e8f0" }} />
                <YAxis tick={{ fontSize: 11 }} tickLine={false} axisLine={false} allowDecimals={false} />
                <Tooltip
                  cursor={{ fill: "#f1f5f9" }}
                  contentStyle={{ fontSize: 12, borderRadius: 8 }}
                />
                <Bar dataKey="requests" name="Requests" fill="#6366f1" radius={[3, 3, 0, 0]} />
                <Bar dataKey="failures" name="Failures" fill="#f43f5e" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            usage.data && usage.data.length === 0 && (
              <p className="text-sm text-muted-foreground">No usage recorded yet.</p>
            )
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Sparkles className="h-4 w-4" /> Recent AI scans
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-1">
          {scans.isLoading && <Skeleton className="h-20 w-full" />}
          {aiScans.map((s) => (
            <Link
              key={s.id}
              href={`/dashboard/scans/${s.id}`}
              className="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-accent"
            >
              <span className="min-w-0 flex-1 truncate text-xs text-foreground">
                {formatUrlPreview(s.recon_teaser?.url)}
              </span>
              {s.security_score != null && (
                <span className="shrink-0 text-[11px] font-semibold text-muted-foreground">
                  score {s.security_score}
                </span>
              )}
              <Badge className={`text-[10px] ${MODE_BADGE[s.ai_mode!] ?? "bg-muted text-muted-foreground"}`}>
                {s.ai_mode}
              </Badge>
              <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" />
            </Link>
          ))}
          {scans.data && aiScans.length === 0 && (
            <p className="text-sm text-muted-foreground">No scans with AI analysis yet.</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <CheckCircle2 className="h-4 w-4" /> What the AI mode means
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {MODES.map((m) => (
            <div key={m.label} className="flex gap-3">
              <Badge className={`h-fit shrink-0 text-[10px] ${m.badge}`}>{m.label}</Badge>
              <p className="text-sm text-muted-foreground">{m.body}</p>
            </div>
          ))}
          <p className="flex items-start gap-2 text-xs text-muted-foreground">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            AI analysis is never exposed in public preview — it appears only in full
            scan details for the scan owner.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function ConfigRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className="flex max-w-[70%] flex-wrap justify-end gap-1 font-medium text-foreground">
        {value}
      </span>
    </div>
  );
}
