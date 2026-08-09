"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Loader2,
  MessageSquare,
  Send,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import {
  AiModelByokPanel,
  AiModelSelector,
  aiSelectionError,
  aiSelectionPayload,
  type AiModelSelection,
} from "@/components/ai-model-select";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { TeaserCard } from "@/components/landing/teaser-card";
import { api, apiError, clearSessionId, getSessionId } from "@/lib/api";
import {
  PROGRESS_BY_STAGE,
  STAGE_LABELS,
  formatUrlPreview,
  scoreColor,
  severityClass,
} from "@/lib/format";
import type {
  FindingPreview,
  ScanPreview,
  ScanProfile,
  StageEntry,
} from "@/lib/types";

type Message =
  | { role: "user"; text: string }
  | { role: "assistant"; text: string; status?: string }
  | { role: "error"; text: string }
  | { role: "result"; scan: ScanPreview; findings: FindingPreview[] };

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export function ScanChat({
  initialScanId,
  presetUrl,
  authed,
}: {
  initialScanId?: number;
  presetUrl?: string;
  authed: boolean;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [url, setUrl] = useState(presetUrl || "");
  const [profile, setProfile] = useState<ScanProfile>("quick");
  const [authorized, setAuthorized] = useState(false);
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const scrollRef = useRef<HTMLDivElement>(null);
  const revealedRef = useRef<Set<string>>(new Set());
  const attemptsRef = useRef(0);
  const finalizedRef = useRef(false);
  const [selection, setSelection] = useState<AiModelSelection>({
    choice: "auto",
    byokModel: "",
    apiKey: "",
  });

  const { data: catalog } = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => api.aiModelCatalog(),
  });

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, progress]);

  const persistMessage = (m: Message) => {
    const payload =
      m.role === "result"
        ? { role: m.role, scan_id: m.scan.id }
        : { role: m.role, text: m.text, status: "status" in m ? m.status ?? null : null };
    void api.createChatMessage(payload).catch(() => {});
  };

  const push = (m: Message) => {
    setMessages((prev) => [...prev, m]);
    persistMessage(m);
  };

  const resumeScan = async (scanId: number) => {
    let scan: ScanPreview;
    try {
      scan = (await api.getScan(scanId, "preview")) as ScanPreview;
    } catch (err) {
      push({ role: "error", text: apiError(err) });
      return;
    }
    push({
      role: "user",
      text: formatUrlPreview(scan.recon_teaser?.url) || "Scan",
    });
    push({
      role: "assistant",
      text: "Scan started — resuming from the landing page.",
    });
    await pollScan(scanId);
  };

  const submit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (running) return;

    const trimmed = url.trim();
    let parsed: URL;
    try {
      parsed = new URL(trimmed);
      if (!/^https?:$/.test(parsed.protocol)) throw new Error("bad protocol");
    } catch {
      push({
        role: "error",
        text: "That doesn't look like a valid HTTP(S) URL. Try something like https://example.com",
      });
      return;
    }
    if (!authed && !authorized) {
      push({
        role: "error",
        text: "Please confirm you have permission to scan this URL before continuing.",
      });
      return;
    }

    const selError = aiSelectionError(selection, catalog);
    if (selError) {
      push({ role: "error", text: selError });
      return;
    }
    const aiPayload = aiSelectionPayload(selection, catalog);

    setRunning(true);
    setProgress(0);
    revealedRef.current = new Set();
    attemptsRef.current = 0;
    finalizedRef.current = false;
    setMessages((prev) => [
      ...prev.filter((m) => m.role !== "error"),
      { role: "user", text: parsed.toString() },
    ]);
    persistMessage({ role: "user", text: parsed.toString() });
    setUrl("");

    const sessionId = getSessionId();
    let scanId: number;
    try {
      const created = await api.createAnonymousScan({
        url: parsed.toString(),
        profile,
        anonymous_session_id: sessionId,
        provider: aiPayload.provider,
        model: aiPayload.model,
        api_key: aiPayload.api_key,
      });
      scanId = created.id;
      if (authed) {
        await api.claim(sessionId);
        clearSessionId();
      }
      push({
        role: "assistant",
        text: `Scan started — scanning ${formatUrlPreview(
          parsed.toString(),
        )}.`,
      });
    } catch (err) {
      push({ role: "error", text: apiError(err) });
      setRunning(false);
      return;
    }

    await pollScan(scanId);
  };

  const pollScan = async (scanId: number) => {
    let job;
    try {
      job = await api.getJob(scanId);
    } catch {
      if (attemptsRef.current++ < 8) {
        setTimeout(() => void pollScan(scanId), 400);
      } else {
        await finalize(scanId);
      }
      return;
    }

    const stages: StageEntry[] = job.stages || [];
    for (const s of stages) {
      if (s.status === "pending") continue;
      if (revealedRef.current.has(s.stage)) continue;
      revealedRef.current.add(s.stage);
      setProgress(PROGRESS_BY_STAGE[s.stage] ?? job.progress);
      push({
        role: "assistant",
        text: STAGE_LABELS[s.stage] || s.stage,
        status: s.status,
      });
      await delay(600);
    }

    setProgress(job.progress);

    if (["COMPLETED", "COMPLETED_WITH_WARNINGS", "FAILED", "CANCELLED"].includes(job.status)) {
      if (job.status === "FAILED") {
        push({
          role: "error",
          text: job.message || "The scan failed. Check the URL and try again.",
        });
        setRunning(false);
      } else {
        await finalize(scanId);
      }
      return;
    }
    if (attemptsRef.current++ > 120) {
      await finalize(scanId);
      return;
    }
    setTimeout(() => void pollScan(scanId), 700);
  };

  const finalize = async (scanId: number) => {
    if (finalizedRef.current) return;
    finalizedRef.current = true;
    setProgress(100);
    try {
      const scan = (await api.getScan(scanId, "preview")) as ScanPreview;
      const findings = (await api.listFindings(scanId, "preview")) as FindingPreview[];
      push({ role: "result", scan, findings });
    } catch (err) {
      push({ role: "error", text: apiError(err) });
    }
    setRunning(false);
  };

  useEffect(() => {
    let cancelled = false;

    const restore = async () => {
      let saved: Awaited<ReturnType<typeof api.listChatMessages>> = [];
      try {
        saved = await api.listChatMessages();
      } catch {
        saved = [];
      }
      if (cancelled) return;

      const restored: Message[] = [];
      for (const m of saved) {
        if (m.role === "result" && m.scan_id != null) {
          try {
            const [scan, findings] = await Promise.all([
              api.getScan(m.scan_id, "preview"),
              api.listFindings(m.scan_id, "preview"),
            ]);
            restored.push({
              role: "result",
              scan: scan as ScanPreview,
              findings: findings as FindingPreview[],
            });
          } catch {
            restored.push({ role: "error", text: "Could not reload scan." });
          }
        } else if (m.role === "user") {
          restored.push({ role: "user", text: m.text || "" });
        } else if (m.role === "error") {
          restored.push({ role: "error", text: m.text || "Something went wrong." });
        } else {
          restored.push({
            role: "assistant",
            text: m.text || "",
            status: m.status ?? undefined,
          });
        }
      }

      if (cancelled) return;
      setMessages(restored);

      const alreadyShown =
        initialScanId != null &&
        restored.some(
          (m) => m.role === "result" && m.scan.id === initialScanId,
        );
      if (initialScanId != null && restored.length === 0 && !alreadyShown) {
        void resumeScan(initialScanId);
      }
    };

    void restore();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialScanId]);

  return (
    <div className="flex h-full flex-col">
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-4 py-6 sm:px-6"
      >
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-600 text-white">
              <MessageSquare className="h-6 w-6" />
            </span>
            <h2 className="mt-4 text-xl font-bold text-foreground">
              Scan a website
            </h2>
            <p className="mt-1 max-w-sm text-sm text-muted-foreground">
              Paste a URL below to run a security scan. You&apos;ll see live
              progress here, then the results.
            </p>
            <div className="mt-6 w-full max-w-xl">
              <Composer
                url={url}
                setUrl={setUrl}
                profile={profile}
                setProfile={setProfile}
                authorized={authorized}
                setAuthorized={setAuthorized}
                running={running}
                authed={authed}
                selection={selection}
                setSelection={setSelection}
                onSubmit={submit}
                centered
              />
            </div>
          </div>
        ) : (
          <div className="mx-auto flex max-w-3xl flex-col gap-4">
            {messages.map((m, i) => {
              if (m.role === "result") {
                return (
                  <div key={i} className="flex justify-center">
                    {authed ? (
                      <AuthedResult scan={m.scan} findings={m.findings} />
                    ) : (
                      <TeaserCard scan={m.scan} findings={m.findings} />
                    )}
                  </div>
                );
              }
              if (m.role === "user") {
                return (
                  <div key={i} className="flex justify-end">
                    <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-4 py-2.5 text-sm text-primary-foreground">
                      {m.text}
                    </div>
                  </div>
                );
              }
              if (m.role === "error") {
                return (
                  <div key={i} className="flex justify-start">
                    <div className="flex max-w-[85%] items-start gap-2 rounded-2xl rounded-bl-sm border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-800">
                      <XCircle className="mt-0.5 h-4 w-4 shrink-0" />
                      {m.text}
                    </div>
                  </div>
                );
              }
              return (
                <div key={i} className="flex justify-start">
                  <div className="flex max-w-[85%] items-center gap-2 rounded-2xl rounded-bl-sm border border-border bg-card px-4 py-2.5 text-sm text-foreground">
                    {m.status === "done" ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
                    ) : m.status ? (
                      <Loader2 className="h-4 w-4 shrink-0 animate-spin text-muted-foreground" />
                    ) : (
                      <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-500" />
                    )}
                    {m.text}
                  </div>
                </div>
              );
            })}

            {running && (
              <div className="space-y-2 px-1">
                <Progress value={progress} className="h-1.5" />
                <p className="text-[11px] text-muted-foreground">{progress}% complete</p>
              </div>
            )}
          </div>
        )}
      </div>

      {messages.length > 0 && (
        <div className="relative bg-card p-4 before:pointer-events-none before:absolute before:inset-x-0 before:bottom-full before:h-6 before:bg-gradient-to-t before:from-card before:to-transparent before:content-['']">
          <Composer
            url={url}
            setUrl={setUrl}
            profile={profile}
            setProfile={setProfile}
            authorized={authorized}
            setAuthorized={setAuthorized}
            running={running}
            authed={authed}
            selection={selection}
            setSelection={setSelection}
            onSubmit={submit}
          />
        </div>
      )}
    </div>
  );
}

function Composer({
  url,
  setUrl,
  profile,
  setProfile,
  authorized,
  setAuthorized,
  running,
  authed,
  selection,
  setSelection,
  onSubmit,
  centered,
}: {
  url: string;
  setUrl: (v: string) => void;
  profile: ScanProfile;
  setProfile: (v: ScanProfile) => void;
  authorized: boolean;
  setAuthorized: (v: boolean) => void;
  running: boolean;
  authed: boolean;
  selection: AiModelSelection;
  setSelection: (s: AiModelSelection) => void;
  onSubmit: (e?: React.FormEvent) => void;
  centered?: boolean;
}) {
  return (
    <form
      onSubmit={onSubmit}
      className={`rounded-2xl border border-border bg-card shadow-sm ${
        centered ? "text-left" : "mx-auto max-w-3xl"
      }`}
    >
      {/* ── Input area ── URL full-width, borderless inside the container ── */}
      <div className="flex items-center px-3 pt-3">
        <Input
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com"
          className="h-10 min-w-0 flex-1 border-0 bg-transparent px-0 shadow-none focus-visible:ring-0"
          inputMode="url"
          disabled={running}
        />
      </div>

      {/* ── BYOK expansion (model select + key) when a BYOK provider is active ── */}
      <AiModelByokPanel
        selection={selection}
        onChange={setSelection}
        disabled={running}
        className="px-3"
      />

      {/* ── Bottom control bar ── quick + auto on the left, Scan on the right ── */}
      <div className="flex items-center justify-between gap-2 px-3 pb-3 pt-2">
        <div className="flex min-w-0 items-center gap-2">
          <Select
            value={profile}
            onValueChange={(v) => setProfile(v as ScanProfile)}
            disabled={running}
          >
            <SelectTrigger className="h-8 text-xs data-[size=default]:h-8">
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
            className="h-8 data-[size=default]:h-8"
          />
        </div>
        <Button
          type="submit"
          variant="default"
          size="icon"
          className="shrink-0 rounded-full"
          disabled={running || !url.trim()}
          aria-label={running ? "Scanning…" : "Scan"}
        >
          {running ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Send className="h-4 w-4" />
          )}
        </Button>
      </div>

      {!authed && (
        <div className="px-3 pb-3">
          <label className="flex cursor-pointer items-start gap-2 text-xs text-muted-foreground">
            <input
              type="checkbox"
              checked={authorized}
              onChange={(e) => setAuthorized(e.target.checked)}
              className="mt-0.5 h-3.5 w-3.5 shrink-0 accent-emerald-600"
            />
            <span className="min-w-0">
              I own this site or have explicit permission from the owner to
              scan it for security vulnerabilities.
            </span>
          </label>
        </div>
      )}
    </form>
  );
}

function AuthedResult({
  scan,
  findings,
}: {
  scan: ScanPreview;
  findings: FindingPreview[];
}) {
  const score = scan.security_score;
  const teaser = scan.recon_teaser;
  return (
    <div className="w-full rounded-2xl border border-border bg-card p-4 shadow-sm">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Scan complete
          </p>
          <p className="mt-0.5 text-sm font-semibold text-foreground">
            {formatUrlPreview(teaser?.url || scan.recon_teaser?.final_url)}
          </p>
        </div>
        {score != null && (
          <div className="flex flex-col items-center">
            <span className="text-2xl font-bold" style={{ color: scoreColor(score) }}>
              {score}
            </span>
            <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
              score
            </span>
          </div>
        )}
      </div>

      {findings.length > 0 && (
        <div className="mt-3 space-y-1.5">
          <p className="text-xs font-medium text-foreground">
            {findings.length} finding{findings.length === 1 ? "" : "s"} detected
          </p>
          {findings.slice(0, 5).map((f) => (
            <div
              key={f.id}
              className="flex items-center justify-between gap-3 rounded-md border border-border bg-card px-3 py-2"
            >
              <span className="truncate text-xs font-medium text-foreground">
                {f.title}
              </span>
              <Badge
                className={`shrink-0 border text-[10px] uppercase ${severityClass(f.severity)}`}
              >
                {f.severity}
              </Badge>
            </div>
          ))}
        </div>
      )}

      <Button
        className="mt-4 w-full"
        render={<Link href={`/dashboard/scans/${scan.id}`} />}
      >
        View full report
        <ArrowRight className="ml-2 h-4 w-4" />
      </Button>
    </div>
  );
}
