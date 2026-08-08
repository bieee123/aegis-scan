import { Suspense } from "react";
import Link from "next/link";
import { AuthForm } from "@/components/auth/auth-form";

export default function RegisterPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-b from-emerald-50/60 to-white px-6 py-12">
      <div className="mb-6">
        <Link href="/" className="text-sm font-medium text-muted-foreground hover:text-foreground">
          â† Back to AegisScan
        </Link>
      </div>
      <Suspense>
        <AuthForm mode="register" />
      </Suspense>
    </main>
  );
}
