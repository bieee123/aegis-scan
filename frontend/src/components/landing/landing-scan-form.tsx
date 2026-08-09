"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Loader2, ScanLine } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  AiModelByokPanel,
  AiModelSelector,
  aiSelectionError,
  aiSelectionPayload,
  type AiModelSelection,
} from "@/components/ai-model-select";
import { api, apiError, getSessionId } from "@/lib/api";
import type { ScanProfile } from "@/lib/types";

const AI_CHOICE_AUTO = "auto";

export function LandingScanForm() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [profile, setProfile] = useState<ScanProfile>("quick");
  const [authorized, setAuthorized] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // AI model selection: "auto" | "free:<provider>" | "byok:<provider>"
  const [selection, setSelection] = useState<AiModelSelection>({
    choice: AI_CHOICE_AUTO,
    byokModel: "",
    apiKey: "",
  });

  const { data: catalog } = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => api.aiModelCatalog(),
  });

  const submit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (running) return;

    const trimmed = url.trim();
    let parsed: URL;
    try {
      parsed = new URL(trimmed);
      if (!/^https?:$/.test(parsed.protocol)) throw new Error("bad protocol");
    } catch {
      setError("Enter a valid HTTP(S) URL, e.g. https://example.com");
      return;
    }
    if (!authorized) {
      setError(
        "Please confirm you own this site or have permission to scan it.",
      );
      return;
    }

    const selError = aiSelectionError(selection, catalog);
    if (selError) {
      setError(selError);
      return;
    }
    const { provider, model, api_key } = aiSelectionPayload(selection, catalog);

    setError(null);
    setRunning(true);
    try {
      const created = await api.createAnonymousScan({
        url: parsed.toString(),
        profile,
        anonymous_session_id: getSessionId(),
        provider,
        model,
        api_key,
      });
      router.push(`/chat?scan=${created.id}`);
    } catch (err) {
      setError(apiError(err));
      setRunning(false);
    }
  };

  const quota = catalog?.free_quota;
  const quotaMessage =
    quota && quota.limit > 0
      ? `${quota.used}/${quota.limit} free analyses used today`
      : null;

  return (
    <div className="mx-auto w-full max-w-2xl">
      <form
        onSubmit={submit}
        className="rounded-2xl border border-border bg-card p-4 shadow-xl"
      >
        {/* ── Section 1: main control row ── URL + quick + auto + Scan ── */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <Input
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              if (error) setError(null);
            }}
            placeholder="https://example.com"
            className="h-11 min-w-0 flex-1 text-sm"
            inputMode="url"
            autoFocus
          />
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Select
              value={profile}
              onValueChange={(v) => setProfile(v as ScanProfile)}
              disabled={running}
            >
              <SelectTrigger className="h-9 text-xs data-[size=default]:h-9">
                <SelectValue placeholder="Profile" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="quick">Quick</SelectItem>
                <SelectItem value="standard">Standard</SelectItem>
              </SelectContent>
            </Select>
            <AiModelSelector
              selection={selection}
              onChange={setSelection}
              disabled={running}
            />
            <Button type="submit" className="h-11 shrink-0" disabled={running || !url.trim()}>
              {running ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <ScanLine className="mr-2 h-4 w-4" />
              )}
              {running ? "Starting…" : "Scan"}
            </Button>
          </div>
        </div>

        <AiModelByokPanel
          selection={selection}
          onChange={setSelection}
          disabled={running}
          className="mt-3"
        />

        {/* ── Section 2: info row ── free-tier usage counter ── */}
        {quotaMessage && (
          <p className="mt-2 text-right text-xs text-muted-foreground">
            {quotaMessage}
          </p>
        )}

        {/* ── Section 3: authorization checkbox ── */}
        <label className="mt-4 flex cursor-pointer items-start gap-2.5 text-xs text-muted-foreground">
          <input
            type="checkbox"
            checked={authorized}
            onChange={(e) => {
              setAuthorized(e.target.checked);
              if (error) setError(null);
            }}
            className="mt-0.5 h-4 w-4 shrink-0 accent-emerald-600"
          />
          <span className="min-w-0">
            I own this site or have explicit permission from the owner to scan
            it for security vulnerabilities.
          </span>
        </label>

        {error && (
          <p className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {error}
          </p>
        )}
      </form>
    </div>
  );
}
