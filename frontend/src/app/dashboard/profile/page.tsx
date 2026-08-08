"use client";

import { UserRound } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export default function ProfilePage() {
  const { t } = useI18n();
  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 pb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">{t("profile.title")}</h1>
        <p className="text-sm text-muted-foreground">{t("profile.subtitle")}</p>
      </div>
      <div className="flex items-center gap-3 rounded-xl border border-border bg-card px-4 py-4 text-sm text-muted-foreground">
        <UserRound className="h-5 w-5" />
        {t("profile.placeholder")}
      </div>
    </div>
  );
}
