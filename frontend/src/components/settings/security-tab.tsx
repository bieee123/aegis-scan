"use client";

import { useQuery } from "@tanstack/react-query";
import {
  CheckCircle2,
  ChevronDown,
  Database,
  FileKey2,
  Globe,
  LockKeyhole,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatUrlPreview } from "@/lib/format";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const CHECKS = [
  {
    title: "Authorize before scanning",
    status: "Enforced",
    statusClass: "bg-emerald-100 text-emerald-700",
    body: "Only scan websites you own or have written permission to test. Every scan requires an explicit authorization confirmation before it runs.",
  },
  {
    title: "Anonymous scans are yours",
    status: "Private",
    statusClass: "bg-emerald-100 text-emerald-700",
    body: "Scans started on the public landing page are tied to a private session. Claim them by signing up or logging in â€” nobody else can see them.",
  },
  {
    title: "Full details stay private",
    status: "Owner-only",
    statusClass: "bg-emerald-100 text-emerald-700",
    body: "Public previews show only a summary. Evidence, remediation and AI analysis are revealed only to the owner of the scan.",
  },
];

const DATA_POLICY = [
  {
    title: "What we store",
    status: "Stored",
    statusClass: "bg-muted text-muted-foreground",
    body: "Scan results, findings, recon data, AI analysis, your scan history, and chat history linked to your account or anonymous session.",
  },
  {
    title: "What is public",
    status: "Public preview",
    statusClass: "bg-amber-100 text-amber-700",
    body: "Only sanitized, truncated summaries: hostname, security score, server header, and a preview list of finding titles. No evidence, no remediation, no AI analysis.",
  },
  {
    title: "What is owner-only",
    status: "Private",
    statusClass: "bg-emerald-100 text-emerald-700",
    body: "Evidence payloads, remediation advice, AI analysis, recon details, and your chat history â€” returned only when you are authenticated as the scan owner.",
  },
];

const COMPLIANCE = [
  { label: "SSRF protection", detail: "Scanning blocked for private/reserved address ranges" },
  { label: "Rate limiting", detail: "Per-request, per-user and per-target scan limits" },
  { label: "Password hashing", detail: "Credentials stored with a secure one-way hash" },
  { label: "Authentication", detail: "JWT bearer tokens guard private endpoints" },
  { label: "Authorization", detail: "Ownership checks gate every full-detail response" },
];

function ExpandableRow({
  icon,
  title,
  status,
  statusClass,
  body,
}: {
  icon: React.ReactNode;
  title: string;
  status: string;
  statusClass: string;
  body: string;
}) {
  return (
    <details className="group rounded-md border border-border bg-card px-3 py-2">
      <summary className="flex cursor-pointer list-none items-center gap-2 text-sm">
        {icon}
        <span className="flex-1 font-medium text-foreground">{title}</span>
        <Badge className={`text-[10px] ${statusClass}`}>{status}</Badge>
        <ChevronDown className="h-4 w-4 text-muted-foreground transition-transform group-open:rotate-180" />
      </summary>
      <p className="mt-2 pl-6 text-sm text-muted-foreground">{body}</p>
    </details>
  );
}

export function SecurityTab() {
  const { data: user } = useQuery({
    queryKey: ["security-me"],
    queryFn: () => api.me(),
    retry: false,
  });
  const owned = useQuery({
    queryKey: ["security-owned-scans"],
    queryFn: () => api.listScans(100, "me"),
    retry: false,
  });

  const myScans = owned.data ?? [];
  const uniqueHosts = new Set(
    myScans
      .map((s) => s.recon_teaser?.url)
      .filter((u): u is string => Boolean(u))
      .map((u) => formatUrlPreview(u)),
  );

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <ShieldAlert className="h-4 w-4" /> Responsible scanning
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {CHECKS.map((c) => (
            <div key={c.title} className="flex gap-3">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <p className="font-medium text-foreground">{c.title}</p>
                  <Badge className={`text-[10px] ${c.statusClass}`}>{c.status}</Badge>
                </div>
                <p className="mt-0.5 text-sm text-muted-foreground">{c.body}</p>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Database className="h-4 w-4" /> Data policy
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {DATA_POLICY.map((d) => (
              <ExpandableRow
                key={d.title}
                icon={<LockKeyhole className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />}
                title={d.title}
                status={d.status}
                statusClass={d.statusClass}
                body={d.body}
              />
            ))}
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldCheck className="h-4 w-4" /> Compliance
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {COMPLIANCE.map((r) => (
                <div
                  key={r.label}
                  className="flex items-center justify-between gap-4 rounded-md border border-border px-3 py-2"
                >
                  <span className="font-medium text-foreground">{r.label}</span>
                  <span className="text-right text-xs text-muted-foreground">{r.detail}</span>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm">
                <FileKey2 className="h-4 w-4" /> Session
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">Signed in as</span>
                <span className="font-medium text-foreground">{user?.email || "â€¦"}</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">Authentication</span>
                <span className="font-medium text-foreground">JWT bearer token</span>
              </div>
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">Data handling</span>
                <span className="font-medium text-foreground">Scan data visible only to you</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Globe className="h-4 w-4" /> Your scans
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {owned.isLoading && <Skeleton className="h-12 w-full" />}
          {owned.error && (
            <p className="text-sm text-muted-foreground">Could not load your scan history.</p>
          )}
          {owned.data && (
            <div className="flex flex-wrap gap-4">
              <div className="rounded-lg border border-border px-4 py-3">
                <p className="text-2xl font-bold text-foreground">{myScans.length}</p>
                <p className="text-xs text-muted-foreground">Scans owned by you</p>
              </div>
              <div className="rounded-lg border border-border px-4 py-3">
                <p className="text-2xl font-bold text-foreground">{uniqueHosts.size}</p>
                <p className="text-xs text-muted-foreground">Unique targets</p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
