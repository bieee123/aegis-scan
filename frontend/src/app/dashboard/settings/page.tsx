"use client";

import { AccountTab } from "@/components/settings/account-tab";

export default function SettingsPage() {
  return (
    <div className="mx-auto w-full max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-600">
          Your account details and preferences.
        </p>
      </div>
      <AccountTab />
    </div>
  );
}
