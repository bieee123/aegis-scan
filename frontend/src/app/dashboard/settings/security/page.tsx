import { SecurityTab } from "@/components/settings/security-tab";

export default function SecuritySettingsPage() {
  return (
    <div className="mx-auto w-full max-w-4xl space-y-6 pb-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Security</h1>
        <p className="text-sm text-muted-foreground">
          Platform security and privacy guarantees.
        </p>
      </div>
      <SecurityTab />
    </div>
  );
}
