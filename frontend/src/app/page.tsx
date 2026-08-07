"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { LandingScanForm } from "@/components/landing/landing-scan-form";
import { useIsAuthed } from "@/lib/use-auth";

export default function Home() {
  const router = useRouter();
  const authed = useIsAuthed();

  useEffect(() => {
    if (authed) router.replace("/dashboard");
  }, [authed, router]);

  return (
    <main className="flex min-h-screen flex-col bg-gradient-to-b from-emerald-50/80 via-white to-white">
      <header className="mx-auto flex w-full max-w-4xl items-center justify-between px-4 py-4">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-white">
            <ShieldCheck className="h-5 w-5" />
          </span>
          <span className="text-base font-bold text-slate-900">AegisScan</span>
        </div>
        <nav className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            render={<a href="/chat" onClick={(e) => { e.preventDefault(); router.push("/chat"); }} />}
          >
            Open chat
          </Button>
          <Button variant="outline" size="sm" render={<a href="/login" onClick={(e) => { e.preventDefault(); router.push("/login"); }} />}>
            Sign in
          </Button>
          <Button size="sm" render={<a href="/register" onClick={(e) => { e.preventDefault(); router.push("/register"); }} />}>
            Get started
          </Button>
        </nav>
      </header>

      <section className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-4 pb-24 pt-6 text-center">
        <span className="mb-4 inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          <Sparkles className="h-3.5 w-3.5" />
          Free website security scanner
        </span>
        <h1 className="max-w-2xl text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          Scan your website for vulnerabilities in seconds
        </h1>
        <p className="mt-4 max-w-xl text-base text-slate-600">
          Enter a URL and get a security score with clear findings — no account
          required for a preview.
        </p>
        <div className="mt-8 w-full">
          <LandingScanForm />
        </div>
      </section>

      <footer className="mx-auto w-full max-w-4xl px-4 py-6 text-center text-xs text-slate-400">
        Only scan websites you own or are authorized to test.
      </footer>
    </main>
  );
}
