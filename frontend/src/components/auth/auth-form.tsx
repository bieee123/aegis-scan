"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  api,
  apiError,
  clearSessionId,
  getSessionId,
  storeAuth,
} from "@/lib/api";

const registerSchema = z
  .object({
    name: z.string().max(255).optional(),
    email: z.string().email("Enter a valid email address"),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .max(128),
    confirm: z.string(),
  })
  .refine((d) => d.password === d.confirm, {
    message: "Passwords do not match",
    path: ["confirm"],
  });

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Enter your password"),
});

type RegisterValues = z.infer<typeof registerSchema>;
type LoginValues = z.infer<typeof loginSchema>;

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = searchParams.get("next");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const isRegister = mode === "register";

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterValues | LoginValues>({
    resolver: zodResolver(isRegister ? registerSchema : loginSchema),
    defaultValues: {
      name: "",
      email: "",
      password: "",
      ...(isRegister ? { confirm: "" } : {}),
    },
  });

  const afterAuth = async (nextPath?: string) => {
    const sessionId = getSessionId();
    let redirectTo = nextPath;
    if (sessionId) {
      try {
        const result = await api.claim(sessionId);
        if (result.claimed_scan_ids.length > 0) {
          redirectTo = `/dashboard/scans/${result.claimed_scan_ids[0]}`;
        }
      } catch {
        // Claim failure should not block sign-in.
      }
      clearSessionId();
    }
    const safe = redirectTo?.startsWith("/dashboard") ? redirectTo : "/dashboard";
    router.push(safe);
    router.refresh();
  };

  const onSubmit = async (values: RegisterValues | LoginValues) => {
    setSubmitting(true);
    setFormError(null);
    try {
      if (isRegister) {
        const v = values as RegisterValues;
        const res = await api.register({
          email: v.email,
          password: v.password,
          name: v.name || null,
        });
        storeAuth(res.access_token, res.user);
        await afterAuth(next || undefined);
      } else {
        const v = values as LoginValues;
        const res = await api.login({ email: v.email, password: v.password });
        storeAuth(res.access_token, res.user);
        await afterAuth(next || undefined);
      }
    } catch (err) {
      setFormError(apiError(err));
      setSubmitting(false);
    }
  };

  return (
    <Card className="w-full max-w-md border-border shadow-xl">
      <CardHeader className="items-center text-center">
        <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-600 text-white">
          <ShieldCheck className="h-6 w-6" />
        </div>
        <CardTitle className="text-xl">
          {isRegister ? "Create your account" : "Welcome back"}
        </CardTitle>
        <CardDescription>
          {isRegister
            ? "Free account to unlock full scan results."
            : "Sign in to view your scans and reports."}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {isRegister && (
            <div className="space-y-2">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                placeholder="Ada Lovelace"
                {...register("name")}
              />
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              placeholder="you@example.com"
              autoComplete="email"
              {...register("email")}
            />
            {errors.email && (
              <p className="text-xs text-red-600">{errors.email.message}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              {...register("password")}
            />
            {errors.password && (
              <p className="text-xs text-red-600">{errors.password.message}</p>
            )}
          </div>
          {isRegister && (
            <div className="space-y-2">
              <Label htmlFor="confirm">Confirm password</Label>
              <Input
                id="confirm"
                type="password"
                autoComplete="new-password"
                {...register("confirm")}
              />
              {(
                errors as Record<
                  string,
                  { message?: string } | undefined
                >
              ).confirm && (
                <p className="text-xs text-red-600">
                  {
                    (errors as Record<string, { message?: string } | undefined>)
                      .confirm?.message
                  }
                </p>
              )}
            </div>
          )}

          {formError && (
            <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {formError}
            </p>
          )}

          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {isRegister ? "Create account" : "Sign in"}
          </Button>
        </form>

        <p className="mt-4 text-center text-sm text-muted-foreground">
          {isRegister ? (
            <>
              Already have an account?{" "}
              <Link
                href={`/login${next ? `?next=${encodeURIComponent(next)}` : ""}`}
                className="font-medium text-emerald-700 hover:underline"
              >
                Sign in
              </Link>
            </>
          ) : (
            <>
              New to AegisScan?{" "}
              <Link
                href={`/register${next ? `?next=${encodeURIComponent(next)}` : ""}`}
                className="font-medium text-emerald-700 hover:underline"
              >
                Create an account
              </Link>
            </>
          )}
        </p>
      </CardContent>
    </Card>
  );
}
