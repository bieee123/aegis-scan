"use client";

import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { LandingChat } from "@/components/landing/landing-chat";
import { RecentScans } from "@/components/landing/recent-scans";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col bg-gradient-to-b from-emerald-50/60 via-white to-white">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-white">
            <ShieldCheck className="h-5 w-5" />
          </span>
          <span className="text-lg font-bold tracking-tight text-slate-900">
            AegisScan
          </span>
        </div>
        <nav className="flex items-center gap-3">
          <Button variant="ghost" size="sm" render={<Link href="/login" />}>
            Sign in
          </Button>
          <Button size="sm" render={<Link href="/register" />}>
            Get started
          </Button>
        </nav>
      </header>

      <section className="mx-auto flex w-full max-w-6xl flex-col items-center px-6 pt-10 text-center">
        <span className="mb-4 inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          Free website security scanner
        </span>
        <h1 className="max-w-2xl text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          Scan your website for vulnerabilities in seconds
        </h1>
        <p className="mt-4 max-w-xl text-base text-slate-600">
          AegisScan checks DNS, TLS, HTTP headers, cookies, CORS and more — then
          gives you a clear, actionable report with an executive summary.
        </p>
      </section>

      <section className="mx-auto flex w-full max-w-6xl flex-col items-center gap-8 px-6 py-10">
        <LandingChat />
        <RecentScans />
      </section>

      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-500">
        AegisScan · security scanning, responsibly. Always scan sites you own or
        are authorized to test.
      </footer>
    </main>
  );
}
