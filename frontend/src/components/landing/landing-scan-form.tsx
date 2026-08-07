"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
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
import { api, apiError, getSessionId } from "@/lib/api";
import type { ScanProfile } from "@/lib/types";

export function LandingScanForm() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [profile, setProfile] = useState<ScanProfile>("quick");
  const [authorized, setAuthorized] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

    setError(null);
    setRunning(true);
    try {
      const created = await api.createAnonymousScan({
        url: parsed.toString(),
        profile,
        anonymous_session_id: getSessionId(),
      });
      router.push(`/chat?scan=${created.id}`);
    } catch (err) {
      setError(apiError(err));
      setRunning(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-2xl">
      <form
        onSubmit={submit}
        className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xl"
      >
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <Input
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              if (error) setError(null);
            }}
            placeholder="https://example.com"
            className="h-11 flex-1 text-sm"
            inputMode="url"
            autoFocus
          />
          <div className="flex gap-2">
            <Select
              value={profile}
              onValueChange={(v) => setProfile(v as ScanProfile)}
              disabled={running}
            >
              <SelectTrigger className="h-11 w-28 text-xs">
                <SelectValue placeholder="Profile" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="quick">Quick</SelectItem>
                <SelectItem value="standard">Standard</SelectItem>
              </SelectContent>
            </Select>
            <Button type="submit" className="h-11" disabled={running || !url.trim()}>
              {running ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <ScanLine className="mr-2 h-4 w-4" />
              )}
              {running ? "Starting…" : "Scan"}
            </Button>
          </div>
        </div>

        <label className="mt-3 flex cursor-pointer items-start gap-2 text-xs text-slate-600">
          <input
            type="checkbox"
            checked={authorized}
            onChange={(e) => {
              setAuthorized(e.target.checked);
              if (error) setError(null);
            }}
            className="mt-0.5 h-3.5 w-3.5 accent-emerald-600"
          />
          <span>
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

      <p className="mt-3 text-center text-xs text-slate-500">
        Free preview results, no sign-up required.{" "}
        <a
          href="/chat"
          onClick={(e) => {
            e.preventDefault();
            router.push("/chat");
          }}
          className="font-medium text-emerald-700 hover:underline"
        >
          Open the chat →
        </a>
      </p>
    </div>
  );
}
