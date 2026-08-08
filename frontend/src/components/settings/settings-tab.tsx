"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, Moon, Palette, Sun, Languages, Monitor } from "lucide-react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import type { LocaleCode, ThemeMode } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const THEME_OPTIONS: { value: ThemeMode; icon: typeof Sun }[] = [
  { value: "light", icon: Sun },
  { value: "dark", icon: Moon },
  { value: "system", icon: Monitor },
];

const LOCALE_OPTIONS: { value: LocaleCode; label: string }[] = [
  { value: "en", label: "English" },
  { value: "id", label: "Indonesia" },
  { value: "zh", label: "中文" },
];

export function SettingsTab() {
  const { t } = useI18n();
  const { theme, setTheme } = useTheme();
  const { locale, setLocale } = useI18n();
  const queryClient = useQueryClient();

  const save = useMutation({
    mutationFn: (patch: { theme?: ThemeMode; locale?: LocaleCode }) =>
      api.updatePreferences(patch),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["me"] });
    },
  });

  const applyTheme = (mode: ThemeMode) => {
    setTheme(mode);
    save.mutate({ theme: mode });
  };

  const applyLocale = (next: LocaleCode) => {
    setLocale(next);
    save.mutate({ locale: next });
  };

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Palette className="h-4 w-4" /> {t("settings.appearance")}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <span className="text-muted-foreground">{t("settings.theme")}</span>
          <div className="grid grid-cols-3 gap-2">
            {THEME_OPTIONS.map(({ value, icon: Icon }) => (
              <button
                key={value}
                type="button"
                onClick={() => applyTheme(value)}
                className={cn(
                  "flex flex-col items-center gap-1.5 rounded-lg border px-3 py-3 transition-colors",
                  theme === value
                    ? "border-primary bg-accent text-accent-foreground"
                    : "border-border bg-card text-muted-foreground hover:bg-accent",
                )}
              >
                <Icon className="h-4 w-4" />
                <span className="text-xs font-medium">
                  {t(`settings.${value}` as const)}
                </span>
                {theme === value && <Check className="h-3 w-3" />}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Languages className="h-4 w-4" /> {t("settings.language")}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <span className="text-muted-foreground">{t("settings.language")}</span>
          <div className="grid grid-cols-3 gap-2">
            {LOCALE_OPTIONS.map(({ value, label }) => (
              <button
                key={value}
                type="button"
                onClick={() => applyLocale(value)}
                className={cn(
                  "rounded-lg border px-3 py-2.5 text-center text-xs font-medium transition-colors",
                  locale === value
                    ? "border-primary bg-accent text-accent-foreground"
                    : "border-border bg-card text-muted-foreground hover:bg-accent",
                )}
              >
                {label}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
