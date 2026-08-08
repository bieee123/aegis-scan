"use client";

import { SettingsTab } from "@/components/settings/settings-tab";
import { useI18n } from "@/lib/i18n";

export default function SettingsPage() {
  const { t } = useI18n();
  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 pb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">{t("settings.title")}</h1>
        <p className="text-sm text-muted-foreground">{t("settings.subtitle")}</p>
      </div>
      <SettingsTab />
    </div>
  );
}
