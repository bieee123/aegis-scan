"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { KeyRound, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { AiModelCatalog } from "@/lib/types";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const PROVIDER_LABELS: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  openrouter: "OpenRouter",
  groq: "Groq",
  google: "Google Gemini",
  mistral: "Mistral",
  deepseek: "DeepSeek",
  xai: "xAI (Grok)",
  together: "Together AI",
  cerebras: "Cerebras",
  fireworks: "Fireworks",
  perplexity: "Perplexity",
  qwen: "Qwen (Alibaba)",
  moonshot: "Moonshot (Kimi)",
  nvidia: "NVIDIA NIM",
  ollama: "Ollama",
};

export function providerLabel(provider: string): string {
  return PROVIDER_LABELS[provider] ?? provider;
}

export type AiModelSelection = {
  /** "auto" | "free:<provider>" | "byok:<provider>" */
  choice: string;
  byokModel: string;
  apiKey: string;
};

export const AI_CHOICE_AUTO = "auto";

export function hasSavedProviderKey(
  catalog: AiModelCatalog | undefined,
  provider: string | null,
): boolean {
  return Boolean(provider && (catalog?.my_keys ?? []).includes(provider));
}

export function aiSelectionPayload(
  selection: AiModelSelection,
  catalog: AiModelCatalog | undefined,
): { provider?: string; model?: string; api_key?: string } {
  const { choice, byokModel, apiKey } = selection;
  if (choice.startsWith("free:")) {
    const provider = choice.slice("free:".length);
    return {
      provider,
      model: catalog?.free.find((f) => f.provider === provider)?.model,
    };
  }
  if (choice.startsWith("byok:")) {
    const provider = choice.slice("byok:".length);
    const useSaved = hasSavedProviderKey(catalog, provider);
    return {
      provider,
      model: byokModel || undefined,
      api_key: useSaved ? undefined : apiKey.trim() || undefined,
    };
  }
  return {};
}

export function aiSelectionError(
  selection: AiModelSelection,
  catalog: AiModelCatalog | undefined,
): string | null {
  if (!selection.choice.startsWith("byok:")) return null;
  const provider = selection.choice.slice("byok:".length);
  if (!hasSavedProviderKey(catalog, provider) && !selection.apiKey.trim()) {
    return "Enter your API key to use your own model.";
  }
  if (!selection.byokModel) {
    return "Select a model for your API key.";
  }
  return null;
}

/** Compact "AI mode" pill — rendered inline next to the scan-profile pill. */
export function AiModelSelector({
  selection,
  onChange,
  disabled,
  className,
}: {
  selection: AiModelSelection;
  onChange: (s: AiModelSelection) => void;
  disabled?: boolean;
  className?: string;
}) {
  const { data: catalog } = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => api.aiModelCatalog(),
  });

  const switchChoice = (v: string | null) =>
    onChange({ choice: v ?? AI_CHOICE_AUTO, byokModel: "", apiKey: selection.apiKey });

  return (
    <Select value={selection.choice} onValueChange={switchChoice} disabled={disabled}>
      <SelectTrigger
        className={cn("h-9 text-xs data-[size=default]:h-9", className)}
      >
        <SelectValue placeholder="AI model" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={AI_CHOICE_AUTO}>
          <Sparkles className="size-3.5 text-muted-foreground" />
          Auto (server default)
        </SelectItem>
        {catalog && catalog.free.length > 0 && (
          <SelectGroup>
            <SelectLabel>Free (server keys)</SelectLabel>
            {catalog.free.map((f) => (
              <SelectItem key={`free:${f.provider}`} value={`free:${f.provider}`}>
                {providerLabel(f.provider)} · {f.model}
              </SelectItem>
            ))}
          </SelectGroup>
        )}
        {catalog &&
          catalog.byok.some((p) => (catalog.my_keys ?? []).includes(p.provider)) && (
            <SelectGroup>
              <SelectLabel>Your saved keys</SelectLabel>
              {catalog.byok
                .filter((p) => (catalog.my_keys ?? []).includes(p.provider))
                .map((p) => (
                  <SelectItem key={`byok:${p.provider}`} value={`byok:${p.provider}`}>
                    <KeyRound className="size-3.5 text-muted-foreground" />
                    {providerLabel(p.provider)}
                  </SelectItem>
                ))}
            </SelectGroup>
          )}
      </SelectContent>
    </Select>
  );
}

/**
 * BYOK expansion shown below the control bar when a "byok:<provider>" option
 * is active: model picker (+ key input unless a key is saved). Renders nothing
 * when no BYOK provider is selected.
 */
export function AiModelByokPanel({
  selection,
  onChange,
  disabled,
  className,
}: {
  selection: AiModelSelection;
  onChange: (s: AiModelSelection) => void;
  disabled?: boolean;
  className?: string;
}) {
  const { data: catalog } = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => api.aiModelCatalog(),
  });

  const byokProvider = useMemo(
    () =>
      selection.choice.startsWith("byok:")
        ? selection.choice.slice("byok:".length)
        : null,
    [selection.choice],
  );

  if (!byokProvider) return null;

  const byokModels =
    catalog?.byok.find((p) => p.provider === byokProvider)?.models ?? [];
  const useSaved = hasSavedProviderKey(catalog, byokProvider);

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <div className="flex flex-col gap-2 rounded-lg border border-border bg-muted/40 p-3 sm:flex-row sm:items-center">
        <Select
          value={selection.byokModel}
          onValueChange={(v) => onChange({ ...selection, byokModel: v ?? "" })}
          disabled={disabled}
        >
          <SelectTrigger className="h-9 w-full text-xs sm:w-52 data-[size=default]:h-9">
            <SelectValue placeholder="Select model" />
          </SelectTrigger>
          <SelectContent>
            {byokModels.map((m) => (
              <SelectItem key={m} value={m}>
                {m}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {!useSaved && (
          <Input
            type="password"
            value={selection.apiKey}
            onChange={(e) => onChange({ ...selection, apiKey: e.target.value })}
            placeholder={`${providerLabel(byokProvider)} API key`}
            className="h-9 flex-1 text-sm"
            autoComplete="new-password"
            data-1p-ignore
            data-lpignore="true"
            disabled={disabled}
          />
        )}
      </div>

      {useSaved && (
        <p className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-400">
          Using your saved {providerLabel(byokProvider)} key from Settings → AI.
          Pick a model above to continue.
        </p>
      )}
    </div>
  );
}
