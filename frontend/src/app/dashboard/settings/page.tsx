"use client";

import { Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AccountTab } from "@/components/settings/account-tab";
import { AiTab } from "@/components/settings/ai-tab";
import { SecurityTab } from "@/components/settings/security-tab";

const TABS = ["account", "ai", "security"] as const;
type Tab = (typeof TABS)[number];

function isTab(v: string | null): v is Tab {
  return v != null && (TABS as readonly string[]).includes(v);
}

function SettingsPageInner() {
  const router = useRouter();
  const params = useSearchParams();
  const tab = isTab(params.get("tab")) ? params.get("tab")! : "account";

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-600">
          Your account details and preferences.
        </p>
      </div>

      <Tabs
        value={tab}
        onValueChange={(v) => {
          router.replace(`/dashboard/settings?tab=${v}`, { scroll: false });
        }}
      >
        <TabsList className="mb-6 flex flex-wrap gap-1">
          <TabsTrigger value="account">Account</TabsTrigger>
          <TabsTrigger value="ai">AI</TabsTrigger>
          <TabsTrigger value="security">Security</TabsTrigger>
        </TabsList>
        <TabsContent value="account" className="mt-4">
          <AccountTab />
        </TabsContent>
        <TabsContent value="ai" className="mt-4">
          <AiTab />
        </TabsContent>
        <TabsContent value="security" className="mt-4">
          <SecurityTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <Suspense fallback={null}>
      <SettingsPageInner />
    </Suspense>
  );
}
