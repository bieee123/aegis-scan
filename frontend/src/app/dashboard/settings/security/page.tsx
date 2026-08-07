"use client";

import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const CHECKS = [
  {
    title: "Authorize before scanning",
    body: "Only scan websites you own or have written permission to test. Every scan requires an explicit authorization confirmation.",
  },
  {
    title: "Anonymous scans are yours",
    body: "Scans started on the public landing page are tied to a private session. Claim them by signing up or logging in — nobody else can see them.",
  },
  {
    title: "Full details stay private",
    body: "Public previews show only a summary. Evidence, remediation and AI analysis are revealed only to the owner of the scan.",
  },
];

export default function SecuritySettingsPage() {
  const { data: user } = useQuery({
    queryKey: ["security-me"],
    queryFn: () => api.me(),
    retry: false,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
          <ShieldCheck className="h-6 w-6" /> Security
        </h1>
        <p className="text-sm text-slate-600">
          Security and responsible-scanning practices.
        </p>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <ShieldAlert className="h-4 w-4" /> Responsible scanning
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {CHECKS.map((c) => (
            <div key={c.title} className="flex gap-3">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <div>
                <p className="font-medium text-slate-800">{c.title}</p>
                <p className="text-sm text-slate-600">{c.body}</p>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Session</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <div className="flex justify-between gap-4">
            <span className="text-slate-500">Signed in as</span>
            <span className="font-medium text-slate-800">
              {user?.email || "…"}
            </span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-slate-500">Authentication</span>
            <span className="font-medium text-slate-800">
              JWT bearer token
            </span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-slate-500">Data handling</span>
            <span className="font-medium text-slate-800">
              Scan data visible only to you
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
