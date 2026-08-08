"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Clock, ScanLine } from "lucide-react";
import { api } from "@/lib/api";
import { useStoredUser } from "@/lib/use-auth";
import { useI18n } from "@/lib/i18n";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDateTime, formatRelative, formatUrlPreview, scoreColor } from "@/lib/format";
import type { ScanStatus } from "@/lib/types";

const ROLE_KEY: Record<string, "profile.role.admin" | "profile.role.user" | "profile.role.guest" | "profile.role.editor"> = {
  admin: "profile.role.admin",
  user: "profile.role.user",
  guest: "profile.role.guest",
  editor: "profile.role.editor",
};

const STATUS_DOT: Record<ScanStatus, string> = {
  QUEUED: "bg-muted-foreground",
  INITIALIZING: "bg-muted-foreground",
  RECON: "bg-blue-500",
  SCANNING: "bg-blue-500",
  ANALYZING: "bg-blue-500",
  GENERATING_REPORT: "bg-blue-500",
  COMPLETED: "bg-emerald-500",
  COMPLETED_WITH_WARNINGS: "bg-amber-500",
  FAILED: "bg-red-500",
  CANCELLED: "bg-muted-foreground",
};

function avatarInitial(name: string | null | undefined, email: string | null | undefined): string {
  const source = name || email || "A";
  return source.slice(0, 1).toUpperCase();
}

function StatItem({ label, value }: { label: string; value: number | null }) {
  return (
    <div className="rounded-lg border border-border p-4">
      <p
        className="text-2xl font-bold text-foreground"
        style={value != null ? { color: scoreColor(value) } : undefined}
      >
        {value != null ? value : "—"}
      </p>
      <p className="mt-1 text-xs text-muted-foreground">{label}</p>
    </div>
  );
}

export default function ProfilePage() {
  const { t } = useI18n();
  const user = useStoredUser();

  const { data: scans, isLoading } = useQuery({
    queryKey: ["profile-scans"],
    queryFn: () => api.listScans(100, "me"),
  });

  const roleKey = user ? ROLE_KEY[user.role.toLowerCase()] ?? "profile.role.user" : "profile.role.user";

  const completed = scans?.filter((s) => s.status === "COMPLETED" || s.status === "COMPLETED_WITH_WARNINGS").length ?? 0;
  const withScore = (scans ?? []).filter((s) => s.security_score != null);
  const latestScore = withScore[0]?.security_score ?? null;
  const averageScore = withScore.length
    ? Math.round(withScore.reduce((acc, s) => acc + (s.security_score ?? 0), 0) / withScore.length)
    : null;

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 pb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">{t("profile.title")}</h1>
        <p className="text-sm text-muted-foreground">{t("profile.subtitle")}</p>
      </div>

      <Card>
        <CardContent className="flex flex-col items-center gap-4 py-8 sm:flex-row sm:items-center">
          <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-2xl font-bold text-white">
            {avatarInitial(user?.name, user?.email)}
          </div>
          <div className="min-w-0 flex-1 text-center sm:text-left">
            <div className="flex flex-col items-center gap-1 sm:flex-row sm:items-center sm:gap-2">
              <h2 className="truncate text-xl font-bold text-foreground">{user?.name || user?.email}</h2>
              <Badge variant="secondary" className="shrink-0">
                {t(roleKey)}
              </Badge>
            </div>
            <p className="truncate text-sm text-muted-foreground">{user?.email}</p>
            <p className="mt-1 flex items-center justify-center gap-1.5 text-xs text-muted-foreground sm:justify-start">
              <Clock className="h-3.5 w-3.5" />
              {t("profile.memberSince")} {formatDateTime(user?.created_at ?? null)}
            </p>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">{t("profile.stats")}</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="grid gap-4 sm:grid-cols-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-16 rounded-lg" />
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <StatItem label={t("profile.totalScans")} value={scans?.length ?? 0} />
              <StatItem label={t("profile.completedScans")} value={completed} />
              <StatItem label={t("profile.latestScore")} value={latestScore} />
              <StatItem label={t("profile.averageScore")} value={averageScore} />
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <ScanLine className="h-4 w-4" /> {t("profile.recentScans")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-11 rounded-lg" />
              ))}
            </div>
          ) : scans && scans.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("profile.noScans")}</p>
          ) : (
            <div className="space-y-0.5">
              {scans?.slice(0, 10).map((s) => (
                <Link
                  key={s.id}
                  href={`/dashboard/scans/${s.id}`}
                  className="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-accent"
                >
                  <span className={`h-2 w-2 shrink-0 rounded-full ${STATUS_DOT[s.status] || "bg-muted-foreground"}`} />
                  <span className="min-w-0 flex-1 truncate text-xs text-foreground">
                    {formatUrlPreview(s.recon_teaser?.url)}
                  </span>
                  <span className="shrink-0 text-[11px] text-muted-foreground">
                    {formatRelative(s.created_at)}
                  </span>
                  {s.security_score != null && (
                    <span className="shrink-0 text-[11px] font-semibold" style={{ color: scoreColor(s.security_score) }}>
                      {s.security_score}
                    </span>
                  )}
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
