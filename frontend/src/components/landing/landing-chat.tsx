"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Loader2, Send, ShieldCheck, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { api, apiError, getSessionId } from "@/lib/api";
import { TeaserCard } from "@/components/landing/teaser-card";
import {
  PROGRESS_BY_STAGE,
  STAGE_LABELS,
  formatUrlPreview,
} from "@/lib/format";
import type {
  FindingPreview,
  ScanPreview,
  ScanProfile,
  StageEntry,
} from "@/lib/types";

type Message =
  | { role: "user"; text: string }
  | { role: "assistant"; text: string; stage?: string; status?: string }
  | { role: "error"; text: string }
  | { role: "teaser"; scan: ScanPreview; findings: FindingPreview[] };

const PROGRESS: Record<string, number> = PROGRESS_BY_STAGE;

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export function LandingChat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Hi! I'm AegisScan. Paste a URL below and I'll scan it for security issues. You'll see live progress, then a free preview of the results.",
    },
  ]);
  const [url, setUrl] = useState("");
  const [profile, setProfile] = useState<ScanProfile>("quick");
  const [authorized, setAuthorized] = useState(false);
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState(0);
  const scrollRef = useRef<HTMLDivElement>(null);
  const revealedRef = useRef<Set<string>>(new Set());
  const attemptsRef = useRef(0);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, progress]);

  const push = (m: Message) => setMessages((prev) => [...prev, m]);

  const submit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (running) return;

    const trimmed = url.trim();
    let parsed: URL;
    try {
      parsed = new URL(trimmed);
      if (!/^https?:$/.test(parsed.protocol)) throw new Error("bad protocol");
    } catch {
      push({ role: "error", text: "That doesn't look like a valid HTTP(S) URL. Try something like https://example.com" });
      return;
    }
    if (!authorized) {
      push({ role: "error", text: "Please confirm you have permission to scan this URL before continuing." });
      return;
    }

    setRunning(true);
    setProgress(0);
    revealedRef.current = new Set();
    attemptsRef.current = 0;
    setMessages((prev) => [
      ...prev.filter((m) => m.role !== "error"),
      { role: "user", text: parsed.toString() },
    ]);
    setUrl("");

    const sessionId = getSessionId();
    let scan: ScanPreview;
    try {
      const created = await api.createAnonymousScan({
        url: parsed.toString(),
        profile,
        anonymous_session_id: sessionId,
      });
      scan = {
        id: created.id,
        target_id: created.target_id,
        profile: created.profile,
        status: created.status,
        security_score: created.security_score,
        ai_mode: created.ai_mode,
        recon_teaser: null,
        started_at: created.started_at,
        completed_at: created.completed_at,
        created_at: created.created_at,
      };
      push({
        role: "assistant",
        text: `Scan #${created.id} started — scanning ${formatUrlPreview(parsed.toString())}.`,
      });
    } catch (err) {
      push({ role: "error", text: apiError(err) });
      setRunning(false);
      return;
    }

    let finalized = false;
    const finalize = async () => {
      if (finalized) return;
      finalized = true;
      setProgress(100);
      try {
        const preview = (await api.getScan(scan.id, "preview")) as ScanPreview;
        const findings = (await api.listFindings(scan.id, "preview")) as FindingPreview[];
        setMessages((prev) => [
          ...prev,
          { role: "teaser", scan: preview, findings },
        ]);
      } catch (err) {
        push({ role: "error", text: apiError(err) });
      }
      setRunning(false);
    };

    const poll = async () => {
      if (finalized) return;
      let job;
      try {
        job = await api.getJob(scan.id);
      } catch {
        if (attemptsRef.current++ < 8) {
          setTimeout(poll, 400);
        } else {
          await finalize();
        }
        return;
      }

      const stages: StageEntry[] = job.stages || [];
      for (const s of stages) {
        if (s.status === "pending") continue;
        if (revealedRef.current.has(s.stage)) continue;
        revealedRef.current.add(s.stage);
        setProgress(PROGRESS[s.stage] ?? job.progress);
        push({
          role: "assistant",
          text: STAGE_LABELS[s.stage] || s.stage,
          stage: s.stage,
          status: s.status,
        });
        await delay(650);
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
          await finalize();
        }
        return;
      }
      if (attemptsRef.current++ > 120) {
        await finalize();
        return;
      }
      setTimeout(poll, 700);
    };

    setTimeout(poll, 250);
  };

  return (
    <Card className="flex w-full max-w-3xl flex-col overflow-hidden border-slate-200 shadow-xl">
      <div className="flex items-center gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3">
        <ShieldCheck className="h-5 w-5 text-emerald-600" />
        <span className="text-sm font-semibold text-slate-900">
          AegisScan Assistant
        </span>
        <Badge variant="outline" className="ml-auto text-[10px] text-slate-500">
          free scan preview
        </Badge>
      </div>

      <div
        ref={scrollRef}
        className="flex max-h-[460px] min-h-[300px] flex-col gap-3 overflow-y-auto bg-slate-50/60 px-4 py-4"
      >
        {messages.map((m, i) => {
          if (m.role === "teaser") {
            return (
              <div key={i} className="flex justify-center">
                <TeaserCard scan={m.scan} findings={m.findings} />
              </div>
            );
          }
          if (m.role === "user") {
            return (
              <div key={i} className="flex justify-end">
                <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-slate-900 px-4 py-2.5 text-sm text-white">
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
          const isFirst = i === 0;
          return (
            <div key={i} className="flex justify-start">
              <div className="flex max-w-[85%] items-center gap-2 rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-700">
                {m.status === "done" ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
                ) : m.status === "running" || (!isFirst && m.status) ? (
                  <Loader2 className="h-4 w-4 shrink-0 animate-spin text-slate-400" />
                ) : (
                  <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600" />
                )}
                {m.text}
              </div>
            </div>
          );
        })}

        {running && (
          <div className="space-y-2 px-1">
            <Progress value={progress} className="h-1.5" />
            <p className="text-[11px] text-slate-500">
              {progress}% complete
            </p>
          </div>
        )}
      </div>

      <form
        onSubmit={submit}
        className="space-y-3 border-t border-slate-200 bg-white p-4"
      >
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <Select value={profile} onValueChange={(v) => setProfile(v as ScanProfile)}>
              <SelectTrigger className="h-9 w-32 text-xs">
                <SelectValue placeholder="Profile" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="quick">Quick</SelectItem>
                <SelectItem value="standard">Standard</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com"
            className="min-w-0 flex-1"
            inputMode="url"
            disabled={running}
          />
          <Button type="submit" disabled={running || !url.trim()}>
            {running ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Send className="mr-2 h-4 w-4" />
            )}
            {running ? "Scanning…" : "Scan"}
          </Button>
        </div>
        <label className="flex cursor-pointer items-start gap-2 text-xs text-slate-600">
          <input
            type="checkbox"
            checked={authorized}
            onChange={(e) => setAuthorized(e.target.checked)}
            className="mt-0.5 h-3.5 w-3.5 accent-emerald-600"
          />
          <span>
            I own this site or have explicit permission from the owner to scan it
            for security vulnerabilities.
          </span>
        </label>
      </form>
    </Card>
  );
}
