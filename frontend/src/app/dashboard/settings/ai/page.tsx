import { AiTab } from "@/components/settings/ai-tab";

export default function AiSettingsPage() {
  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 pb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">AI Settings</h1>
        <p className="text-sm text-muted-foreground">
          AI analysis configuration and provider status.
        </p>
      </div>
      <AiTab />
    </div>
  );
}
